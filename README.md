# Indexing Strategies and Query Optimization in MongoDB

## 1. Project Overview

This project implements and compares three MongoDB indexing strategies to evaluate their impact on query performance:

- No Index
- Single-field Index
- Compound Index

The same dataset and query are used across all three configurations to ensure a consistent comparison.

## 2. Dataset

The project uses the official MongoDB Sample Dataset archive, which contains multiple sample databases, including `sample_mflix`, `sample_airbnb`, `sample_analytics`, `sample_geospatial`, and `sample_restaurants`.

Only the `movies` collection from `sample_mflix` is used in this project. It contains **21,349 documents**.

A separate collection named `movies_benchmark` was created as a copy of the original collection for experimental purposes. The original collection remains unchanged.

**Dataset download:**  
https://atlas-education.s3.amazonaws.com/sampledata.archive

## 3. Indexing Configurations

The following configurations are implemented:

| Strategy | Index Configuration |
|---|---|
| No Index | Default `_id_` index only |
| Single-field Index | Ascending index on `year` |
| Compound Index | Ascending index on `year` and `imdb.rating` |

All configurations use the same query:

```python
query = {
    "year": 1995,
    "imdb.rating": {"$gte": 7.0}
}
```

## 4. Program Workflow

Each benchmark script performs the following operations:

1. Connects to the local MongoDB server.
2. Accesses the `movies_benchmark` collection.
3. Configures the required indexing strategy.
4. Executes the query and retrieves MongoDB execution statistics.
5. Performs two warm-up executions.
6. Measures ten query executions using Python's `time.perf_counter()`.
7. Calculates average, minimum, and maximum execution times.
8. Displays execution statistics and benchmark results in the terminal.

## 5. Repository Structure

| File / Folder | Description |
|---|---|
| `No_Index.py` | No Index implementation |
| `Single_Field_Index.py` | Single-field Index implementation |
| `Compound_Index.py` | Compound Index implementation |
| `create_benchmark_collection.py` | Creates the experimental collection |
| `check_benchmark_collection.py` | Checks collection documents and indexes |
| `inspect_database.py` | Inspects the original database |
| `check_fields.py` | Checks relevant dataset fields |
| `test_connection.py` | Tests the MongoDB connection |
| `benchmark_results.csv` | Recorded benchmark measurements |
| `screenshots/` | Execution evidence and screenshots |

## 6. Installation and Execution

### Prerequisites

- MongoDB Community Server
- Python 3
- MongoDB Database Tools

Install the required Python dependency:

```bash
python -m pip install pymongo
```

### Step 1: Download and Restore the Dataset

Download `sampledata.archive` using the link in Section 2.

Place the archive in the project directory and restore it:

```bash
mongorestore --uri="mongodb://localhost:27017" --archive=sampledata.archive
```

### Step 2: Create the Experimental Collection

Run:

```bash
python create_benchmark_collection.py
```

This creates `movies_benchmark` as a copy of `sample_mflix.movies`.

Run this script only if the experimental collection does not already exist. If it exists, verify it before proceeding.

### Step 3: Verify the Collection

Run:

```bash
python check_benchmark_collection.py
```

The expected collection size is 21,349 documents, with only the default `_id_` index before benchmarking.

### Step 4: Execute the Benchmark Scripts

Run each strategy separately:

**No Index**

```bash
python No_Index.py
```

**Single-field Index**

```bash
python Single_Field_Index.py
```

**Compound Index**

```bash
python Compound_Index.py
```

Each script displays the selected indexing strategy, MongoDB execution plan, documents examined, documents returned, and execution time measurements.

## 7. Execution Evidence

The `screenshots/` directory contains screenshots of the actual source code and successful benchmark executions.

The `benchmark_results.csv` file provides the recorded numerical measurements for all three indexing configurations.

Execution times may vary depending on hardware, cache state, and system conditions. The results in this repository represent the recorded experimental runs.