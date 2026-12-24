from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
collection = client["sample_mflix"]["movies"]

print("Year statistics:")
print("Minimum year:", collection.find_one(
    {"year": {"$exists": True}},
    sort=[("year", 1)]
)["year"])

print("Maximum year:", collection.find_one(
    {"year": {"$exists": True}},
    sort=[("year", -1)]
)["year"])

print("\nMovies from 1995:")
print(collection.count_documents({"year": 1995}))

print("\nMovies from 1995 with IMDb rating >= 7:")
print(collection.count_documents({
    "year": 1995,
    "imdb.rating": {"$gte": 7.0}
}))

print("\nDocuments with year:")
print(collection.count_documents({"year": {"$exists": True}}))

print("Documents with IMDb rating:")
print(collection.count_documents({"imdb.rating": {"$exists": True}}))

client.close()
