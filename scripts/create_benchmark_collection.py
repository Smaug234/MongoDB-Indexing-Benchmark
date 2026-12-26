from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")

db = client["sample_mflix"]
source = db["movies"]
target_name = "movies_benchmark"

if target_name in db.list_collection_names():
    print("Collection already exists. No changes made.")

else:
    source.aggregate([
        {"$out": target_name}
    ])

    target = db[target_name]

    print("Copy completed!")
    print("Original documents:", source.count_documents({}))
    print("Benchmark documents:", target.count_documents({}))

    print("\nBenchmark indexes:")
    for name, info in target.index_information().items():
        print(name, info)

client.close()
