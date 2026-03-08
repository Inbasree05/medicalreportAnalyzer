import os
from pymongo import MongoClient

# Use local MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

try:
    client = MongoClient(MONGO_URI)
    db = client["medanalyzer"]

    # Initialize collections
    users_collection = db["users"]
    reports_collection = db["reports"]
    test_results_collection = db["test_results"]
    
    # Ensure indexes
    users_collection.create_index("email", unique=True)
    
    print("[Database] Connected successfully to local MongoDB")
except Exception as e:
    print(f"[Database] Error connecting to MongoDB: {e}")
