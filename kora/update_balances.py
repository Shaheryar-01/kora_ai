#!/usr/bin/env python3
"""
Updates user balances from latest transactions.
"""

import pandas as pd
from pathlib import Path

TRANSACTIONS_FILE = Path("social_banking/final_transactions_database.xlsx")
USERS_FILE = Path("social_banking/users_data_updated.xlsx")
OUTPUT_EXCEL = Path("users_updated.xlsx")
OUTPUT_CSV = Path("users_updated.csv")

tx = pd.read_excel(TRANSACTIONS_FILE, dtype={"account_number": str})
users = pd.read_excel(USERS_FILE, dtype={"account_number": str})

tx["date"] = pd.to_datetime(tx["date"], errors="coerce")

latest_idx = tx.groupby("account_number")["date"].idxmax()
latest_tx = tx.loc[latest_idx, ["account_number", "balance_usd", "balance_pkr"]].copy()

latest_tx.rename(columns={"balance_usd": "current_balance_usd",
                          "balance_pkr": "current_balance_pkr"},
                 inplace=True)

merged = users.merge(latest_tx,
                     on="account_number",
                     how="left",
                     suffixes=("", "_new"))

for col in ("current_balance_usd", "current_balance_pkr"):
    merged[col] = merged[f"{col}_new"].combine_first(merged[col])
    merged.drop(columns=f"{col}_new", inplace=True)

merged.to_excel(OUTPUT_EXCEL, index=False)
merged.to_csv(OUTPUT_CSV, index=False)
print(f"✔ Updated balances written to:\n   {OUTPUT_EXCEL}\n   {OUTPUT_CSV}")

def update_balances(tx_path, users_path, out_xlsx="users_updated.xlsx", out_csv="users_updated.csv"):
    """Convenience wrapper for updating balances."""
    globals().update(
        TRANSACTIONS_FILE=Path(tx_path),
        USERS_FILE=Path(users_path),
        OUTPUT_EXCEL=Path(out_xlsx),
        OUTPUT_CSV=Path(out_csv),
    )
    import importlib, sys
    module = sys.modules[__name__]
    importlib.reload(module)