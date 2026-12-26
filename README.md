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

The extended benchmark is implemented in `benchmark_extended.py`. It uses the separate `bench_ext` database and does not modify the original dataset or the initial `movies_benchmark` collection.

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

## 6. Experimental Results and Output Files

The benchmark scripts generate CSV files and graphs for quantitative analysis.

| File | Description |
|---|---|
| `benchmark_results.csv` | Results of the initial three-strategy experiment |
| `raw_times.csv` | Individual latency measurements from the extended experiment |
| `summary.csv` | Aggregated latency, execution statistics, and CPU results |
| `overhead.csv` | Insertion time, write CPU measurements, and index storage size |
| `cpu_results.csv` | CPU utilization measurements for query workloads |
| `environment.txt` | Software versions, operating system, and benchmark parameters |
| `fig_scalability.png` | Query latency across different collection sizes |
| `fig_selectivity.png` | Query latency comparison across query patterns |
| `fig_cpu.png` | CPU utilization comparison across index configurations |

The CSV files contain the numerical measurements used for the Results and Discussion section. The graphs provide visual comparisons of the measured performance.

## 7. Repository Structure

| File / Folder | Description |
|---|---|
| `No_Index.py` | Initial No Index benchmark |
| `Single_Field_Index.py` | Initial Single-field Index benchmark |
| `Compound_Index.py` | Initial Compound Index benchmark |
| `benchmark_extended.py` | Extended benchmark implementation |
| `create_benchmark_collection.py` | Creates the initial experimental collection |
| `check_benchmark_collection.py` | Checks the initial collection and its indexes |
| `inspect_database.py` | Inspects the original database |
| `check_fields.py` | Checks relevant dataset fields |
| `test_connection.py` | Tests the MongoDB connection |
| `benchmark_results.csv` | Initial experiment results |
| `raw_times.csv` | Extended experiment raw measurements |
| `summary.csv` | Extended experiment summary |
| `overhead.csv` | Index and write overhead measurements |
| `cpu_results.csv` | CPU measurements |
| `environment.txt` | Experiment environment and parameters |
| `fig_scalability.png` | Scalability graph |
| `fig_selectivity.png` | Selectivity graph |
| `fig_cpu.png` | CPU utilization graph |
| `screenshots/` | Screenshots of implementation and execution |

## 8. Installation and Execution

### 8.1 Prerequisites

Install:

- MongoDB Community Server
- Python 3
- MongoDB Database Tools

Install the required Python dependencies:

```bash
python -m pip install pymongo matplotlib psutil
```

Start the local MongoDB server and verify that it is accessible at:

```text
mongodb://localhost:27017
```

### 8.2 Restore the Dataset

Download `sampledata.archive` using the link in Section 3.

Restore the archive:

```bash
mongorestore --uri="mongodb://localhost:27017" --archive=sampledata.archive
```

### 8.3 Prepare the Initial Benchmark Collection

Create the separate `movies_benchmark` collection:

```bash
python create_benchmark_collection.py
```

Verify the collection:

```bash
python check_benchmark_collection.py
```

The expected collection size is 21,349 documents.

### 8.4 Run the Initial Experiment

Execute each script separately:

```bash
python No_Index.py
python Single_Field_Index.py
python Compound_Index.py
```

### 8.5 Run the Extended Experiment

Execute:

```bash
python benchmark_extended.py
```

The script creates and uses the experimental collections in `bench_ext` and generates the extended benchmark output files listed in Section 6.

**Note:** Running the extended benchmark rebuilds its `movies_x1`, `movies_x5`, and `movies_x10` collections. It does not modify `sample_mflix.movies` or the initial `movies_benchmark` collection.

## 9. Reproducibility and Limitations

The experiments were conducted on a local MongoDB server. Query execution times may vary depending on hardware, cache state, and background system activity.

The extended dataset sizes are generated by duplicating the original documents. Consequently, the scalability results represent controlled tests with larger collection sizes, not measurements from independently collected datasets.

Latency measurements are performed through PyMongo and include result retrieval. They should not be interpreted as server-only execution time.

CPU measurements are collected separately during sustained workloads. Write overhead measurements cover insertion time and index storage size; deletion is performed to clean up the inserted batch.

The recorded environment and benchmark parameters are provided in `environment.txt` to support reproducibility.