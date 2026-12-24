from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")

db = client["sample_mflix"]
collection = db["movies"]

print("Database:", db.name)
print("Collection:", collection.name)
print("Documents:", collection.count_documents({}))

print("\nExisting indexes:")
for name, info in collection.index_information().items():
    print(name, info)

print("\nSample document:")
print(collection.find_one({}, {"_id": 0}))

client.close()
