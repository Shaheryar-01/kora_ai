from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["bank_database"]
transactions = db["transactions"]

print(db.list_collection_names())