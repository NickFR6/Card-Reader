# Debug account matching

import pandas as pd
from src.account_matcher import normalize_company_name
from fuzzywuzzy import fuzz

csv_path = "examples/WATERSTONE ACCOUNTS 2025- WATERSTONE 2025 ACCOUNT LIST 8.27.25.csv"
df = pd.read_csv(csv_path, on_bad_lines='skip')

card_company = "C&L Plumbing Supply Inc."
card_company_norm = normalize_company_name(card_company)

print(f"Card company: {card_company}")
print(f"Normalized: {card_company_norm}")
print(f"\nSearching through {len(df)} accounts...\n")

# Search for matches
for idx, row in df.iterrows():
    account_company = row.get("Account Name", "")
    if not account_company or (isinstance(account_company, float) and pd.isna(account_company)):
        continue

    account_company_norm = normalize_company_name(account_company)
    score = fuzz.token_sort_ratio(card_company_norm, account_company_norm)

    if score >= 70:  # Show high matches
        print(f"Score: {score}")
        print(f"  Account: {account_company}")
        print(f"  Normalized: {account_company_norm}")
        print(f"  Address: {row.get('Address', 'N/A')}")
        print(f"  City: {row.get('City', 'N/A')}, State: {row.get('State', 'N/A')}")
        print()
