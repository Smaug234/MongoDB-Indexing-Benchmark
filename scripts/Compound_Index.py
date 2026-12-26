from pymongo import MongoClient
import time

client = MongoClient("mongodb://localhost:27017")

db = client["sample_mflix"]
collection = db["movies_benchmark"]

query = {
    "year": 1995,
    "imdb.rating": {"$gte": 7.0}
}

collection.drop_indexes()
collection.create_index([
    ("year", 1),
    ("imdb.rating", 1)
])

print("Strategy: Compound Index (year + imdb.rating)")
print("Indexes:", collection.index_information())

explain = db.command("explain", {
    "find": "movies_benchmark",
    "filter": query
}, verbosity="executionStats")

print("\nQuery Execution Statistics:")
print("Winning plan:", explain["queryPlanner"]["winningPlan"])
print("Documents examined:", explain["executionStats"]["totalDocsExamined"])
print("Documents returned:", explain["executionStats"]["nReturned"])

for _ in range(2):
    list(collection.find(query, {"_id": 0, "title": 1}))

times = []

for i in range(10):
    start = time.perf_counter()

    results = list(
        collection.find(query, {"_id": 0, "title": 1})
    )

    end = time.perf_counter()
    times.append((end - start) * 1000)

print("\nBenchmark Results:")
print("Documents returned:", len(results))
print("Average execution time:", round(sum(times) / len(times), 4), "ms")
print("Minimum execution time:", round(min(times), 4), "ms")
print("Maximum execution time:", round(max(times), 4), "ms")

client.close()
