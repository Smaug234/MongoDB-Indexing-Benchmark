import csv
import platform
import random
import statistics
import time
import threading

import psutil
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pymongo

from pymongo import MongoClient
from bson import ObjectId

SCALES = [1, 5, 10]

ROUNDS = 3
WARMUP = 5
RUNS = 10

WRITE_DOCS = 5000

random.seed(42)


INDEXES = {
    "none": None,

    "year": [
        ("year", 1)
    ],

    "rating": [
        ("imdb.rating", 1)
    ],

    "year_rating": [
        ("year", 1),
        ("imdb.rating", 1)
    ],

    "rating_year": [
        ("imdb.rating", 1),
        ("year", 1)
    ],

    "covering": [
        ("year", 1),
        ("imdb.rating", 1),
        ("title", 1)
    ],
}


QUERIES = {
    "Q1_medium": {
        "year": 1995,
        "imdb.rating": {"$gte": 7.0}
    },

    "Q2_narrow": {
        "year": 1995,
        "imdb.rating": {"$gte": 8.0}
    },

    "Q3_broad": {
        "year": {"$gte": 2000},
        "imdb.rating": {"$gte": 5.0}
    },
}

PROJECTION = {
    "_id": 0,
    "title": 1
}


client = MongoClient(
    "mongodb://localhost:27017",
    serverSelectionTimeoutMS=5000
)

client.admin.command("ping")

source = list(
    client["sample_mflix"]["movies"].find({})
)

if not source:
    raise SystemExit(
        "sample_mflix.movies is empty. Restore the dataset first."
    )

if len(source) < WRITE_DOCS:
    raise SystemExit(
        "Not enough source documents for the write benchmark."
    )

db = client["bench_ext"]

print("MongoDB connection successful.")
print(f"Source documents: {len(source):,}")


def find_mongod_process():

    for process in psutil.process_iter(["pid", "name"]):

        try:
            name = (process.info["name"] or "").lower()

            if name in ("mongod.exe", "mongod"):
                print(
                    f"MongoDB process found. PID: {process.pid}"
                )
                return process

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    raise RuntimeError(
        "Could not find the mongod process. "
        "Make sure MongoDB Server is running."
    )


mongod_process = find_mongod_process()


CPU_SAMPLE_DURATION = 2.0
CPU_SAMPLE_INTERVAL = 0.1


def measure_cpu(process, operation):
    """Measure mongod CPU while a deliberately sustained operation runs."""
    samples = []
    stop_event = threading.Event()

    # Establish a baseline for psutil's next non-blocking CPU reading.
    process.cpu_percent(interval=None)

    def sample_cpu():
        while not stop_event.wait(CPU_SAMPLE_INTERVAL):
            try:
                samples.append(process.cpu_percent(interval=None))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break

    start_cpu = process.cpu_times()
    start_wall = time.perf_counter()

    sampler = threading.Thread(target=sample_cpu, daemon=True)
    sampler.start()

    try:
        result = operation()
    finally:
        end_wall = time.perf_counter()
        end_cpu = process.cpu_times()
        stop_event.set()
        sampler.join()

    wall_time = end_wall - start_wall
    cpu_time = (
        (end_cpu.user + end_cpu.system)
        - (start_cpu.user + start_cpu.system)
    )

    # Average utilization is based on actual mongod CPU time over wall time.
    average_cpu = cpu_time / wall_time * 100 if wall_time > 0 else 0.0

    # Peak is the highest periodic psutil sample during the same interval.
    maximum_cpu = max(samples) if samples else 0.0

    return (
        result,
        round(average_cpu, 2),
        round(max(maximum_cpu, average_cpu), 2),
        len(samples),
    )


def stages(plan):

    plan = plan.get("queryPlan", plan)

    names = []

    while plan:

        names.append(plan["stage"])

        plan = plan.get("inputStage")

    return " > ".join(names)



def build(scale):

    coll = db[f"movies_x{scale}"]

    coll.drop()

    for _ in range(scale):

        documents = [
            {
                **document,
                "_id": ObjectId()
            }
            for document in source
        ]

        coll.insert_many(documents)

    return coll


def save(name, rows):

    if not rows:
        print(f"Skipping empty file: {name}")
        return

    with open(name, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=rows[0].keys()
        )

        writer.writeheader()
        writer.writerows(rows)


raw = []
plans = {}
overhead = []
cpu_results = []


for scale in SCALES:

    coll = build(scale)

    size = len(source) * scale

    print(f"\n=== {size:,} documents ===")

    for rnd in range(1, ROUNDS + 1):

        order = list(INDEXES)

        random.shuffle(order)

        for index_name in order:

            # Reset custom indexes.
            coll.drop_indexes()

            keys = INDEXES[index_name]

            if keys:
                coll.create_index(
                    keys,
                    name=index_name
                )


            for query_name, query in QUERIES.items():

                explain = db.command(
                    "explain",
                    {
                        "find": coll.name,
                        "filter": query,
                        "projection": PROJECTION
                    },
                    verbosity="executionStats"
                )

                stats = explain["executionStats"]

                plans[
                    (size, index_name, query_name)
                ] = {
                    "plan": stages(
                        explain["queryPlanner"]["winningPlan"]
                    ),

                    "keys_examined": stats["totalKeysExamined"],

                    "docs_examined": stats["totalDocsExamined"],

                    "returned": stats["nReturned"]
                }

                for _ in range(WARMUP):

                    list(
                        coll.find(query, PROJECTION)
                    )

                def run_queries():

                    times = []

                    for _ in range(RUNS):

                        start = time.perf_counter()

                        list(
                            coll.find(query, PROJECTION)
                        )

                        elapsed = (
                            time.perf_counter() - start
                        ) * 1000

                        times.append(round(elapsed, 4))

                    return times

                query_times = run_queries()

                def run_cpu_queries():
                    cpu_start = time.perf_counter()
                    while time.perf_counter() - cpu_start < CPU_SAMPLE_DURATION:
                        list(coll.find(query, PROJECTION))

                _, cpu_mean, cpu_max, cpu_samples = measure_cpu(
                    mongod_process,
                    run_cpu_queries
                )

                for run, ms in enumerate(query_times, start=1):

                    raw.append({
                        "documents": size,
                        "index": index_name,
                        "query": query_name,
                        "round": rnd,
                        "run": run,
                        "time_ms": ms
                    })

                cpu_results.append({
                    "documents": size,
                    "index": index_name,
                    "query": query_name,
                    "round": rnd,
                    "cpu_mean_pct": cpu_mean,
                    "cpu_max_pct": cpu_max,
                    "cpu_samples": cpu_samples
                })

            batch = [
                {
                    **document,
                    "_id": ObjectId()
                }
                for document in random.sample(
                    source,
                    WRITE_DOCS
                )
            ]

            def insert_batch():

                start = time.perf_counter()

                coll.insert_many(batch)

                elapsed = (
                    time.perf_counter() - start
                ) * 1000

                return round(elapsed, 2)

            insert_ms = insert_batch()

            coll.delete_many({
                "_id": {
                    "$in": [
                        document["_id"]
                        for document in batch
                    ]
                }
            })

            def run_cpu_writes():
                cpu_start = time.perf_counter()

                while time.perf_counter() - cpu_start < CPU_SAMPLE_DURATION:
                    cpu_batch = [
                        {
                            **document,
                            "_id": ObjectId()
                        }
                        for document in random.sample(source, WRITE_DOCS)
                    ]

                    coll.insert_many(cpu_batch)

                    coll.delete_many({
                        "_id": {
                            "$in": [
                                document["_id"]
                                for document in cpu_batch
                            ]
                        }
                    })

            _, write_cpu_mean, write_cpu_max, write_cpu_samples = measure_cpu(
                mongod_process,
                run_cpu_writes
            )

            stats = next(
                coll.aggregate([
                    {
                        "$collStats": {
                            "storageStats": {}
                        }
                    }
                ])
            )

            index_sizes = stats["storageStats"]["indexSizes"]

            index_bytes = index_sizes.get(index_name, 0)

            overhead.append({
                "documents": size,
                "index": index_name,
                "round": rnd,
                "insert_ms": insert_ms,
                "write_cpu_mean_pct": write_cpu_mean,
                "write_cpu_max_pct": write_cpu_max,
                "write_cpu_samples": write_cpu_samples,
                "index_size_KB": round(
                    index_bytes / 1024,
                    1
                )
            })

            print(
                f"Round {rnd}: {index_name} completed."
            )

summary = []

for (size, index_name, query_name), info in plans.items():

    times = [
        row["time_ms"]
        for row in raw
        if (
            row["documents"],
            row["index"],
            row["query"]
        ) == (
            size,
            index_name,
            query_name
        )
    ]

    cpu_rows = [
        row
        for row in cpu_results
        if (
            row["documents"],
            row["index"],
            row["query"]
        ) == (
            size,
            index_name,
            query_name
        )
    ]

    summary.append({

        "documents": size,

        "index": index_name,

        "query": query_name,

        **info,

        "mean_ms": round(
            statistics.mean(times),
            3
        ),

        "std_ms": round(
            statistics.stdev(times),
            3
        ),

        "median_ms": round(
            statistics.median(times),
            3
        ),

        "p95_ms": round(
            statistics.quantiles(
                times,
                n=20,
                method="inclusive"
            )[-1],
            3
        ),

        "mean_cpu_pct": round(
            statistics.mean(
                row["cpu_mean_pct"]
                for row in cpu_rows
            ),
            2
        ),

        "max_cpu_pct": round(
            max(
                row["cpu_max_pct"]
                for row in cpu_rows
            ),
            2
        )
    })


save("raw_times.csv", raw)

save("summary.csv", summary)

save("overhead.csv", overhead)

save("cpu_results.csv", cpu_results)


with open("environment.txt", "w", encoding="utf-8") as file:

    file.write(
        f"OS: {platform.platform()}\n"
        f"Python: {platform.python_version()}\n"
        f"PyMongo: {pymongo.version}\n"
        f"MongoDB: {client.server_info()['version']}\n"
        f"Source documents: {len(source)}\n"
        f"Scales: {SCALES}\n"
        f"Rounds: {ROUNDS}\n"
        f"Warm-up runs: {WARMUP}\n"
        f"Measured runs: {RUNS}\n"
        f"CPU sample duration: {CPU_SAMPLE_DURATION} seconds\n"
        f"CPU sample interval: {CPU_SAMPLE_INTERVAL} seconds\n"
    )

plt.figure(figsize=(7, 5))

for name in INDEXES:

    rows = [
        row
        for row in summary
        if row["index"] == name
        and row["query"] == "Q1_medium"
    ]

    plt.errorbar(
        [row["documents"] for row in rows],
        [row["mean_ms"] for row in rows],
        yerr=[row["std_ms"] for row in rows],
        marker="o",
        capsize=3,
        label=name
    )

plt.yscale("log")

plt.xlabel("Documents in collection")
plt.ylabel("Mean query time (ms, log scale)")

plt.title("Query Performance and Scalability")

plt.legend()

plt.tight_layout()

plt.savefig(
    "fig_scalability.png",
    dpi=300
)

plt.close()


plt.figure(figsize=(8, 5))

largest = len(source) * max(SCALES)

for i, name in enumerate(INDEXES):

    rows = [
        row
        for row in summary
        if row["index"] == name
        and row["documents"] == largest
    ]

    positions = [
        x + i * 0.13
        for x in range(len(QUERIES))
    ]

    values = [
        next(
            row["mean_ms"]
            for row in rows
            if row["query"] == query_name
        )
        for query_name in QUERIES
    ]

    plt.bar(
        positions,
        values,
        width=0.13,
        label=name
    )

plt.xticks(
    [
        x + 0.33
        for x in range(len(QUERIES))
    ],
    list(QUERIES)
)

plt.yscale("log")

plt.ylabel("Mean query time (ms, log scale)")

plt.title("Query Selectivity Comparison")

plt.legend()

plt.tight_layout()

plt.savefig(
    "fig_selectivity.png",
    dpi=300
)

plt.close()

plt.figure(figsize=(8, 5))

cpu_rows = [
    row
    for row in summary
    if row["documents"] == largest
    and row["query"] == "Q1_medium"
]

plt.bar(
    [row["index"] for row in cpu_rows],
    [row["mean_cpu_pct"] for row in cpu_rows]
)

plt.xlabel("Index configuration")

plt.ylabel("Average MongoDB CPU utilization (%)")

plt.title(
    "CPU Utilization During Query Execution "
    f"({largest:,} documents)"
)

plt.tight_layout()

plt.savefig(
    "fig_cpu.png",
    dpi=300
)

plt.close()

print("\nBenchmark completed successfully.")

print("\nGenerated files:")

print("- raw_times.csv")
print("- summary.csv")
print("- overhead.csv")
print("- cpu_results.csv")
print("- environment.txt")
print("- fig_scalability.png")
print("- fig_selectivity.png")
print("- fig_cpu.png")

client.close()
