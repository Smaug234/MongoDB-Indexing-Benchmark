from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")

try:
    client.admin.command("ping")
    print("Successfully connected to MongoDB!")

except Exception as e:
    print("Connection failed:", e)

finally:
    client.close()
