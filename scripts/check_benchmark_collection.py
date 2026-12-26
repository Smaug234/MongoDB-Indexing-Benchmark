from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")

db = client["sample_mflix"]
collection = db["movies_benchmark"]

print("Documents:", collection.count_documents({}))

print("\nIndexes:")
for name, info in collection.index_information().items():
    print(name, info)

client.close()
