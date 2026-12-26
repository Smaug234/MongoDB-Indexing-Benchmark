# Indexing Strategies and Query Optimization in MongoDB

## 1. Project Overview

This project evaluates the impact of different MongoDB indexing strategies on query performance.

The implementation consists of two experiments:

- **Initial Experiment:** comparison of No Index, Single-field Index, and Compound Index configurations using one query.
- **Extended Experiment:** evaluation of six index configurations using different query patterns and collection sizes. Additional measurements cover latency, CPU utilization, scalability, selectivity, ablation, and index overhead.

The experiments use the MongoDB Sample Mflix dataset and a local MongoDB server.

## 2. Technologies and Environment

- MongoDB Community Server 9.0.9
- Python 3.13.2
- PyMongo 4.20.3
- MongoDB Compass
- MongoDB Database Tools 100.20.1
- Visual Studio Code
- Matplotlib
- psutil

The recorded environment details and benchmark parameters are available in `environment.txt`.

## 3. Dataset

The experiments use the `movies` collection from the official MongoDB Sample Mflix dataset.

- Database: `sample_mflix`
- Original collection: `movies`
- Original document count: 21,349

For the initial experiment, a separate collection named `movies_benchmark` was created as a copy of the original collection.

The extended experiment uses separate collections in the `bench_ext` database:

| Collection | Documents |
|---|---:|
| `movies_x1` | 21,349 |
| `movies_x5` | 106,745 |
| `movies_x10` | 213,490 |

The larger collections were produced by duplicating documents from the original dataset. They provide controlled data volumes for scalability testing and are not independent real-world datasets.

The original `sample_mflix.movies` collection is preserved.

**Dataset download:**

https://atlas-education.s3.amazonaws.com/sampledata.archive

The dataset archive is not included in this repository.

## 4. Initial Experiment

### 4.1 Indexing Configurations

Three configurations were compared:

| Strategy | Index Configuration |
|---|---|
| No Index | Default `_id_` index only |
| Single-field Index | Ascending index on `year` |
| Compound Index | Ascending index on `year` and `imdb.rating` |

### 4.2 Experimental Query

The same query was executed under all three configurations:

```python
query = {
    "year": 1995,
    "imdb.rating": {"$gte": 7.0}
}
```

The query selects movies released in 1995 with an IMDb rating of at least 7.0. The projection returns movie titles.

### 4.3 Procedure

Each configuration followed the same procedure:

1. Remove previously created custom indexes.
2. Create the required index configuration.
3. Retrieve query execution statistics using MongoDB `executionStats`.
4. Perform two warm-up executions.
5. Measure ten query executions.
6. Calculate average, minimum, and maximum execution times.

Query duration was measured in milliseconds using Python's `time.perf_counter()`. The measurement includes retrieving query results through PyMongo.

## 5. Extended Experiment

The extended benchmark is implemented in `scripts/benchmark_extended.py`. It uses the separate `bench_ext` database and does not modify the original dataset or the initial `movies_benchmark` collection.

### 5.1 Indexing Configurations

Six configurations were evaluated:

| Configuration | Index Definition |
|---|---|
| No Index | No custom index |
| Year | Single-field index on `year` |
| Rating | Single-field index on `imdb.rating` |
| Year + Rating | Compound index on `year`, then `imdb.rating` |
| Rating + Year | Compound index on `imdb.rating`, then `year` |
| Covering | Compound index on `year`, `imdb.rating`, and `title` |

These configurations allow comparison of individual indexes, compound index field order, and the inclusion of the projected field in a covering-index configuration.

### 5.2 Query Patterns

Three query patterns were used:

| Query | Conditions | Purpose |
|---|---|---|
| Q1 — Medium | `year = 1995`, `imdb.rating >= 7.0` | Medium selectivity |
| Q2 — Narrow | `year = 1995`, `imdb.rating >= 8.0` | Narrower result set |
| Q3 — Broad | `year >= 2000`, `imdb.rating >= 5.0` | Broader result set |

All queries use the same projection, returning the `title` field.

### 5.3 Benchmark Procedure

The extended experiment uses three collection sizes: 1×, 5×, and 10× the original dataset.

For each collection size:

1. Build the experimental collection.
2. Randomize the order of index configurations.
3. Remove previous custom indexes and create the current configuration.
4. Retrieve execution statistics using `executionStats`.
5. Perform five warm-up executions for each query.
6. Measure ten executions per query.
7. Repeat the benchmark for three rounds.
8. Record latency, execution statistics, CPU measurements, and index overhead.

Each combination of collection size, index configuration, and query therefore has 30 measured latency executions.

### 5.4 Ablation Study

The ablation study evaluates the contribution of individual indexed fields by comparing different index configurations.

The following comparisons are performed:

- **Year vs. Year + Rating:** evaluates the effect of adding `imdb.rating` to the `year` index.
- **Rating vs. Year + Rating:** evaluates the effect of adding `year` to the `imdb.rating` index.
- **Year + Rating vs. Rating + Year:** evaluates the effect of changing the field order in the compound index.
- **Year + Rating vs. Covering:** evaluates the effect of including `title` in the compound index.

Query latency, documents examined, keys examined, and execution plans are used to assess the impact of these changes.

### 5.5 Evaluation Metrics

The extended experiment records the following metrics:

- **Query Latency:** average, median, standard deviation, and 95th percentile of measured query times.
- **CPU Utilization:** average and maximum MongoDB process CPU utilization during separate sustained query workloads.
- **Execution Statistics:** winning execution plan, keys examined, documents examined, and documents returned.
- **Scalability:** query performance as collection size increases from 21,349 to 213,490 documents.
- **Selectivity:** performance differences between medium, narrow, and broad query patterns.
- **Index Overhead:** index storage size and insertion time for a batch of 5,000 documents.

CPU measurements are collected separately from the short latency measurements. Write overhead is measured by inserting a batch of 5,000 documents and then deleting that batch. The recorded insertion time measures the insert operation.

## 6. Repository Structure

The repository is organized into separate folders for Python scripts, experimental results, graphs, and screenshots.

```text
MongoDB-Indexing-Benchmark/
│
├── graphs/
│   ├── fig_cpu.png
│   ├── fig_scalability.png
│   └── fig_selectivity.png
│
├── results/
│   ├── benchmark_results.csv
│   ├── raw_times.csv
│   ├── summary.csv
│   ├── overhead.csv
│   └── cpu_results.csv
│
├── screenshots/
│
├── scripts/
│   ├── No_Index.py
│   ├── Single_Field_Index.py
│   ├── Compound_Index.py
│   ├── benchmark_extended.py
│   ├── create_benchmark_collection.py
│   ├── check_benchmark_collection.py
│   ├── inspect_database.py
│   ├── check_fields.py
│   └── test_connection.py
│
├── environment.txt
└── README.md
```

### 6.1 Python Scripts

The `scripts/` directory contains the Python files used to prepare the database, inspect the dataset, and execute the experiments.

| Script | Description |
|---|---|
| `test_connection.py` | Tests the connection to the local MongoDB server and checks database availability. |
| `inspect_database.py` | Inspects the database and its collections. |
| `check_fields.py` | Checks the relevant fields in the dataset before running the benchmarks. |
| `create_benchmark_collection.py` | Creates the separate `movies_benchmark` collection for the initial experiment. |
| `check_benchmark_collection.py` | Verifies the benchmark collection and its indexes. |
| `No_Index.py` | Executes the initial benchmark without additional indexes. |
| `Single_Field_Index.py` | Executes the initial benchmark using a single-field index on `year`. |
| `Compound_Index.py` | Executes the initial benchmark using a compound index on `year` and `imdb.rating`. |
| `benchmark_extended.py` | Runs the extended experiment, including scalability, selectivity, ablation comparisons, CPU utilization, and index overhead measurements. |

### 6.2 Output Files

The benchmark scripts generate CSV files and graphs for quantitative analysis.

| File | Description |
|---|---|
| `results/benchmark_results.csv` | Results of the initial three-strategy experiment. |
| `results/raw_times.csv` | Individual latency measurements from the extended experiment. |
| `results/summary.csv` | Aggregated latency, execution statistics, and CPU results. |
| `results/overhead.csv` | Insertion time, write CPU measurements, and index storage size. |
| `results/cpu_results.csv` | CPU utilization measurements for query workloads. |
| `environment.txt` | Software versions, operating system, and benchmark parameters. |
| `graphs/fig_scalability.png` | Query latency across different collection sizes. |
| `graphs/fig_selectivity.png` | Query latency comparison across query patterns. |
| `graphs/fig_cpu.png` | CPU utilization comparison across index configurations. |

The CSV files contain the numerical measurements used for the Results and Discussion section. The graphs provide visual comparisons of the measured performance.

## 7. Installation and Execution

### 7.1 Prerequisites

Install:

- MongoDB Community Server
- Python 3.13.2
- MongoDB Database Tools

Install the required Python dependencies:

```bash
python -m pip install pymongo matplotlib psutil
```

Start the local MongoDB server and verify that it is accessible at:

```text
mongodb://localhost:27017
```

### 7.2 Restore the Dataset

Download `sampledata.archive` using the link in Section 3.

Restore the archive:

```bash
mongorestore --uri="mongodb://localhost:27017" --archive=sampledata.archive
```

### 7.3 Prepare the Initial Benchmark Collection

Create the separate `movies_benchmark` collection:

```bash
python scripts/create_benchmark_collection.py
```

Verify the collection:

```bash
python scripts/check_benchmark_collection.py
```

The expected collection size is 21,349 documents.

### 7.4 Run the Initial Experiment

Execute each script separately:

```bash
python scripts/No_Index.py
python scripts/Single_Field_Index.py
python scripts/Compound_Index.py
```

### 7.5 Run the Extended Experiment

Execute:

```bash
python scripts/benchmark_extended.py
```

The script creates and uses the experimental collections in `bench_ext` and generates the extended benchmark output files listed in Section 6.2.

**Note:** Running the extended benchmark rebuilds its `movies_x1`, `movies_x5`, and `movies_x10` collections. It does not modify `sample_mflix.movies` or the initial `movies_benchmark` collection.

## 8. Reproducibility and Limitations

The experiments were conducted on a local MongoDB server. Query execution times may vary depending on hardware, cache state, and background system activity.

The extended dataset sizes are generated by duplicating the original documents. Consequently, the scalability results represent controlled tests with larger collection sizes, not measurements from independently collected datasets.

Latency measurements are performed through PyMongo and include result retrieval. They should not be interpreted as server-only execution time.

CPU measurements are collected separately during sustained workloads. Write overhead measurements cover insertion time and index storage size; deletion is performed to clean up the inserted batch.

The recorded environment and benchmark parameters are provided in `environment.txt` to support reproducibility.

