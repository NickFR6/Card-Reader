# Quick test of card extraction with Ed Remsen card

from src.card_processor import extract_card_data
from src.account_matcher import load_accounts_csv, match_account

# Test with Ed Remsen card
with open("examples/20251008_154815.jpg", "rb") as f:
    image_bytes = f.read()

print("Testing card extraction with Ed Remsen card...")
card_data = extract_card_data(image_bytes)

if card_data:
    print(f"\n[SUCCESS] EXTRACTION SUCCESS!")
    print(f"  Name: {card_data.name}")
    print(f"  Title: {card_data.title}")
    print(f"  Company: {card_data.company}")
    print(f"  Address: {card_data.address}")
    print(f"  Phone: {card_data.phone}")
    print(f"  Email: {card_data.email}")
    print(f"  Confidence: {card_data.confidence:.0%}")

    # Test account matching
    print(f"\nTesting account matching...")
    accounts_df = load_accounts_csv()
    account_match = match_account(card_data.company, card_data.address or "", accounts_df)

    print(f"\n[SUCCESS] ACCOUNT MATCH RESULT:")
    print(f"  Account: {account_match.account_name or 'None'}")
    print(f"  Confidence: {account_match.confidence:.0%}")
    print(f"  Status: {account_match.status}")
    print(f"  Matched by: {account_match.matched_by}")

else:
    print("\n[FAIL] Extraction failed!")
