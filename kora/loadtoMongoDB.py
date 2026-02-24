import pandas as pd
from pymongo import MongoClient

transactions_df = pd.read_excel("final_dataset.xlsx")

transactions_df["name"] = transactions_df["name"].astype(str)
transactions_df["cnic"] = transactions_df["cnic"].astype(str)
transactions_df["account_number"] = transactions_df["account_number"].astype(str)

print("Dataset shape:", transactions_df.shape)
print("Columns:", transactions_df.columns.tolist())

print("\nDataset verification:")
print(f"Unique names: {transactions_df['name'].nunique()}")
print(f"Unique CNICs: {transactions_df['cnic'].nunique()}")
print(f"Unique account numbers: {transactions_df['account_number'].nunique()}")

print("\nCNIC to Account mapping:")
cnic_accounts = transactions_df.groupby('cnic')['account_number'].nunique()
print("Accounts per CNIC:")
print(cnic_accounts)

print("\nSample data:")
print(transactions_df[['name', 'cnic', 'account_number', 'date', 'type', 'description']].head())

client = MongoClient("mongodb://localhost:27017/")
db = client["bank_database"]
transactions_col = db["transactions"]

transactions_col.delete_many({})
transactions_col.insert_many(transactions_df.to_dict(orient="records"))

print(f"\n✅ {len(transactions_df)} transaction records successfully loaded to MongoDB.")

print("\nMongoDB verification:")
total_docs = transactions_col.count_documents({})
print(f"Total documents in MongoDB: {total_docs}")

cnics_in_db = transactions_col.distinct("cnic")
print(f"Unique CNICs in MongoDB: {cnics_in_db}")

for cnic in cnics_in_db:
    accounts = transactions_col.distinct("account_number", {"cnic": cnic})
    name = transactions_col.find_one({"cnic": cnic})["name"]
    print(f"CNIC {cnic} ({name}): {len(accounts)} accounts - {accounts}")

print("\n✅ Database setup complete!")