# src/account_matcher.py

"""Account matching using fuzzy string matching with company name and address."""

import os
import re
from typing import Optional
from dataclasses import dataclass

import pandas as pd
from fuzzywuzzy import fuzz

@dataclass
class AccountMatch:
    """Account matching result."""
    account_name: Optional[str]
    confidence: float
    status: str
    matched_by: str

# Cache for accounts dataframe
_accounts_cache = None

def load_accounts_csv() -> pd.DataFrame:
    """Load accounts CSV once and cache in memory."""
    global _accounts_cache

    if _accounts_cache is not None:
        return _accounts_cache

    csv_path = "examples/WATERSTONE ACCOUNTS 2025- WATERSTONE 2025 ACCOUNT LIST 8.27.25.csv"

    if not os.path.exists(csv_path):
        print(f"WARNING: Accounts CSV not found at {csv_path}")
        return pd.DataFrame()

    try:
        # Read CSV with lenient error handling
        df = pd.read_csv(csv_path, encoding='utf-8', skipinitialspace=True)
        print(f"  -> Loaded {len(df)} accounts from CSV")
        _accounts_cache = df
        return df
    except Exception as e:
        # Try with error_bad_lines=False for older pandas
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                df = pd.read_csv(csv_path, encoding='utf-8', skipinitialspace=True, on_bad_lines='skip')
                print(f"  -> Loaded {len(df)} accounts from CSV (some rows skipped due to formatting)")
                _accounts_cache = df
                return df
        except:
            print(f"Error loading accounts CSV: {e}")
            return pd.DataFrame()

def match_account(card_company: str, card_address: str, accounts_df: pd.DataFrame) -> AccountMatch:
    """
    Match business card to account using TWO factors: company name + address.

    ALGORITHM:
    1. Find company name matches using fuzzy string matching
    2. Among matches, verify address proximity (city/state/zip)
    3. Calculate combined confidence score: company 70% + address 30%
    4. Return best match if confidence ≥ 80%
    """
    if not card_company:
        return AccountMatch(None, 0.0, "unlinked", "none")

    if accounts_df.empty:
        return AccountMatch(None, 0.0, "unlinked", "none")

    card_company_norm = normalize_company_name(card_company)

    best_matches = []
    for idx, row in accounts_df.iterrows():
        # NOTE: CSV columns are shifted - actual company name is in "Account #" column
        account_company = row.get("Account #", "")
        if not account_company or (isinstance(account_company, float) and pd.isna(account_company)):
            continue

        account_company_norm = normalize_company_name(account_company)

        # Use token_sort_ratio for handling variations
        company_score = fuzz.token_sort_ratio(card_company_norm, account_company_norm)

        if company_score >= 60:
            best_matches.append({
                "account_name": account_company,
                "company_score": company_score,
                "address": row.get("Account Status", ""),  # CSV is shifted - address is in Account Status column
                "city": row.get("Address", ""),  # City is in Address column
                "state": row.get("City", ""),  # State is in City column
                "zip": row.get("State", "")  # Zip is in State column
            })

    if not best_matches:
        return AccountMatch(None, 0.0, "unlinked", "none")

    # Verify address proximity for each match
    for match in best_matches:
        address_score = calculate_address_score(
            card_address,
            match["address"],
            match["city"],
            match["state"],
            match["zip"]
        )

        # Combined score: company 70% + address 30%
        match["total_score"] = (match["company_score"] * 0.7 + address_score * 0.3)
        match["confidence"] = match["total_score"] / 100.0

    # Sort by total score and get best match
    best_matches.sort(key=lambda x: x["total_score"], reverse=True)
    best = best_matches[0]

    # Determine status based on confidence
    if best["confidence"] >= 0.80:
        status = "auto_linked"
    elif best["confidence"] >= 0.60:
        status = "needs_review"
    else:
        status = "unlinked"

    return AccountMatch(
        account_name=best["account_name"] if status != "unlinked" else None,
        confidence=best["confidence"],
        status=status,
        matched_by="company_and_address" if best["confidence"] >= 0.60 else "none"
    )

def normalize_company_name(company: str) -> str:
    """
    Normalize company name for better matching.
    Remove: Inc, LLC, Co., punctuation
    Lowercase everything
    """
    if not company or (isinstance(company, float) and pd.isna(company)):
        return ""

    company = str(company)
    normalized = company.lower()

    # Remove common suffixes
    suffixes = [" inc", " llc", " co", " corp", " corporation", " company", " ltd"]
    for suffix in suffixes:
        normalized = normalized.replace(suffix, "")

    # Remove punctuation except spaces
    normalized = re.sub(r'[^\w\s]', '', normalized)

    # Collapse whitespace
    normalized = re.sub(r'\s+', ' ', normalized).strip()

    return normalized

def calculate_address_score(card_address: str, account_address: str,
                           account_city: str, account_state: str,
                           account_zip: str) -> float:
    """
    Calculate address proximity score (0-100).

    STRATEGY:
    - Exact match on city + state = 90 points
    - Partial street address match = +10 points (bonus)
    - ZIP match = +10 points (bonus)
    """
    if not card_address:
        return 0.0

    card_address_lower = card_address.lower()
    score = 0.0

    # Extract city and state from card address
    # Handle NaN values
    if account_city and not (isinstance(account_city, float) and pd.isna(account_city)):
        if str(account_city).lower() in card_address_lower:
            score += 60

    if account_state and not (isinstance(account_state, float) and pd.isna(account_state)):
        if str(account_state).lower() in card_address_lower:
            score += 30

    # Bonus for ZIP match
    if account_zip and not (isinstance(account_zip, float) and pd.isna(account_zip)):
        if str(account_zip) in card_address:
            score += 10

    return min(score, 100.0)
