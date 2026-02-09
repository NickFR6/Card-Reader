# Business Card Reader System Rules

## CRITICAL CONSTRAINTS

**NEVER use these libraries or services:**
- pytesseract or any OCR libraries (unreliable for business cards)
- Google Document AI (overkill and expensive)
- Mindee or any paid OCR APIs
- HTML parsing libraries (bs4, lxml)
- Local databases (SQLite, PostgreSQL - use Google Contacts)

**ONLY use these approved libraries:**
- **LLM providers**: `anthropic`, `google-generativeai`
- **Google APIs**: `google-auth`, `google-auth-oauthlib`, `google-api-python-client`
- **Core processing**: `pandas` (CSV reading only), `requests`
- **String matching**: `difflib`, `fuzzywuzzy` (for account matching)
- **Built-ins**: `email`, `re`, `os`, `datetime`, `base64`, `json`

## BREVITY ENFORCEMENT RULES

### Forbidden Code Patterns:
- **No verbose variable names**: `extracted_business_card_data` → `card_data`
- **No unnecessary classes**: Use functions unless state is truly needed
- **No nested ifs**: Use early returns and guard clauses
- **No comment blocks**: Code should be self-explanatory
- **No try/except everywhere**: Handle errors at boundaries only

### Required Patterns:
```python
# Use dataclasses for structure
@dataclass
class CardData:
    name: str
    title: str
    company: str
    address: str
    phone: str
    email: str

# Use early returns
def match_account(company: str, address: str) -> Optional[str]:
    if not company:
        return None
    matches = find_company_matches(company)
    if not matches:
        return None
    return verify_address_match(matches, address)

# Use list/dict comprehensions
high_confidence_matches = [m for m in matches if m['score'] >= 0.8]
```

## EMAIL PROCESSING WORKFLOW

### Real-Time Card Processing:
1. Monitor waterstoneexpenses@gmail.com for new emails with image attachments
2. Extract card data using LLM vision (Claude primary, Gemini fallback)
3. Match to accounts CSV using company + address
4. Check Google Contacts for existing person (by name)
5. Create new or update existing contact
6. Send confirmation email with match status
7. Mark email as read

### No Batch Processing:
- Process each card immediately as email arrives
- No queuing or delayed processing
- User gets instant confirmation

## ACCOUNT MATCHING RULES

### Two-Factor Matching Algorithm:
```python
def match_account(card_company: str, card_address: str, accounts_df: pd.DataFrame) -> dict:
    """
    Match business card to account using TWO factors: company name + address.
    
    Confidence Score Calculation:
    - Company name match: 0-70 points (fuzzy string matching)
    - Address proximity: 0-30 points (city/state/zip matching)
    - Total score: 0-100 (converted to 0.0-1.0 confidence)
    
    Decision Thresholds:
    - ≥80% confidence: Auto-link to account
    - 60-79% confidence: Email user for confirmation
    - <60% confidence: Mark as "Unlinked"
    
    Returns:
        {
            "account_name": "ABC Tile Company",
            "confidence": 0.92,
            "status": "auto_linked"  # or "needs_review" or "unlinked"
        }
    """
```

### Fuzzy String Matching:
- Use `difflib.SequenceMatcher` or `fuzzywuzzy` for company name comparison
- Normalize strings: lowercase, remove "Inc", "LLC", "Co", punctuation
- Example matches:
  - "ABC Tile Company" ↔ "ABC Tile Co." = 95% match
  - "Smith & Sons" ↔ "Smith and Sons LLC" = 88% match

### Address Verification:
- Extract city, state, ZIP from card address
- Compare to showroom address in accounts CSV
- Partial matches acceptable (same city + state = good enough)

## MUSICAL CHAIRS CONTACT MANAGEMENT

### The "Person Switched Companies" Logic:
```python
def handle_contact(card_data: CardData, contacts_service) -> str:
    """
    Smart contact creation/update handling job-hopping in the industry.
    
    Logic Tree:
    1. Search Google Contacts by NAME (not email - people change emails)
    2. If contact exists:
        a. Compare company names
        b. If same company → Skip (duplicate card)
        c. If different company → Update contact (they moved jobs)
    3. If contact doesn't exist → Create new contact
    
    Returns: "created" | "updated" | "skipped"
    """
    existing = search_contacts_by_name(card_data.name, contacts_service)
    
    if not existing:
        return create_contact(card_data, contacts_service)
    
    if existing.company == card_data.company:
        return "skipped"  # Duplicate card
    
    # Person switched companies - update their info
    update_contact(existing.id, card_data, contacts_service)
    return "updated"
```

### Why Search by Name, Not Email:
- People often change email when switching companies
- Name is the stable identifier
- Prevents creating duplicate contacts for same person

## GOOGLE CONTACTS INTEGRATION

### Custom Field Structure:
```python
CUSTOM_FIELDS = {
    "Account": "matched_account_name_from_csv",
    "AccountStatus": "Linked | Unlinked | Needs Review",
    "DateAdded": "2025-10-08",
    "CardSource": "Email"
}
```

### Contact Creation Pattern:
```python
def create_contact(card_data: CardData, account_match: dict, contacts_service):
    """
    Create contact in Google Contacts with all fields populated.
    """
    contact = {
        "names": [{"givenName": card_data.name.split()[0], "familyName": " ".join(card_data.name.split()[1:])}],
        "emailAddresses": [{"value": card_data.email}],
        "phoneNumbers": [{"value": card_data.phone}],
        "organizations": [{"name": card_data.company, "title": card_data.title}],
        "addresses": [{"formattedValue": card_data.address}],
        "userDefined": [
            {"key": "Account", "value": account_match.get("account_name", "Unlinked")},
            {"key": "AccountStatus", "value": account_match.get("status", "unlinked")},
            {"key": "DateAdded", "value": datetime.now().strftime("%Y-%m-%d")},
            {"key": "CardSource", "value": "Email"}
        ]
    }
    return contacts_service.people().createContact(body=contact).execute()
```

### Update Pattern (When Person Moves):
```python
def update_contact(contact_id: str, new_card_data: CardData, account_match: dict, contacts_service):
    """
    Update existing contact with new company info (they switched jobs).
    """
    # Get existing contact
    existing = contacts_service.people().get(resourceName=contact_id, personFields="names,emailAddresses").execute()
    
    # Update company, title, account link
    updated_contact = {
        "emailAddresses": [{"value": new_card_data.email}],  # New email
        "organizations": [{"name": new_card_data.company, "title": new_card_data.title}],  # New company
        "userDefined": [
            {"key": "Account", "value": account_match.get("account_name", "Unlinked")},
            {"key": "AccountStatus", "value": account_match.get("status", "unlinked")}
        ]
    }
    return contacts_service.people().updateContact(
        resourceName=contact_id,
        updatePersonFields="emailAddresses,organizations,userDefined",
        body=updated_contact
    ).execute()
```

## LLM VISION EXTRACTION

### Prompt Engineering for Business Cards:
```python
CARD_EXTRACTION_PROMPT = """
Extract ALL information from this business card image. Return ONLY a JSON object with these exact fields:

{
    "name": "Full name of person",
    "title": "Job title / position",
    "company": "Company name",
    "address": "Full street address including city, state, zip",
    "phone": "Phone number",
    "email": "Email address",
    "linkedin": "LinkedIn URL if present, else null",
    "confidence": 0.95
}

CRITICAL RULES:
- If a field is not visible/readable, use null
- Format phone numbers as (XXX) XXX-XXXX
- Preserve exact company name spelling
- Include full address with city, state, ZIP
- Confidence score: 0.0-1.0 based on image clarity
"""
```

### Fallback Provider Pattern:
```python
def extract_card_data(image_bytes: bytes) -> Optional[CardData]:
    """Try Anthropic first, fall back to Gemini if fails."""
    providers = [
        (extract_with_anthropic, "Anthropic"),
        (extract_with_gemini, "Gemini")
    ]
    
    for provider_func, provider_name in providers:
        try:
            result = provider_func(image_bytes)
            if result and result.get("name") and result.get("company"):
                print(f"✓ Extracted with {provider_name}")
                return CardData(**result)
        except Exception as e:
            print(f"✗ {provider_name} failed: {e}")
            continue
    
    return None  # All providers failed
```

## EMAIL CONFIRMATION PATTERN

### Successful Processing Email:
```python
def send_confirmation_email(card_data: CardData, account_match: dict, action: str, user_email: str):
    """
    Send confirmation email after processing card.
    
    action: "created" | "updated" | "skipped"
    """
    status_emoji = {
        "auto_linked": "✅",
        "needs_review": "⚠️",
        "unlinked": "❓"
    }
    
    subject = f"Business Card Processed - {card_data.name}"
    
    body = f"""
{status_emoji[account_match['status']]} Contact {action.upper()}: {card_data.name}

📧 Email: {card_data.email}
📱 Phone: {card_data.phone}
🏢 Company: {card_data.company}
💼 Title: {card_data.title}
🏠 Address: {card_data.address}

🔗 Account Link: {account_match.get('account_name', 'Not in account list')}
📊 Match Confidence: {account_match.get('confidence', 0) * 100:.0f}%

{'✅ Auto-linked to account' if account_match['status'] == 'auto_linked' else ''}
{'⚠️ Please confirm account link' if account_match['status'] == 'needs_review' else ''}
{'❓ Company not found in account list' if account_match['status'] == 'unlinked' else ''}

Reply with "WRONG ACCOUNT: [Correct Account Name]" if incorrect.
    """
    
    send_email(user_email, subject, body)
```

### Failed Processing Email:
```python
def send_error_email(filename: str, error_msg: str, user_email: str):
    """Email user when card extraction fails."""
    subject = f"❌ Could Not Process Card - {filename}"
    body = f"""
Could not extract information from business card: {filename}

Error: {error_msg}

Please try:
1. Resend with clearer photo (better lighting, focused)
2. Rotate image if card is sideways
3. Email card data manually: Name, Company, Email, Phone

I'll keep trying to improve!
    """
    send_email(user_email, subject, body)
```

## CSV HANDLING RULES

### Read-Only Access:
```python
def load_accounts_csv(csv_path: str) -> pd.DataFrame:
    """
    Load accounts CSV for matching ONLY.
    NEVER write to this file - it's read-only.
    """
    df = pd.read_csv(csv_path)
    
    # Normalize company names for better matching
    df['company_normalized'] = df['CompanyName'].str.lower().str.strip()
    
    # Cache in memory - don't reload on every card
    return df
```

### Never Modify CSV:
- Even if card has unknown company, DO NOT add row to CSV
- Mark contact as "Unlinked" instead
- User manually adds new accounts to CSV if needed

## FILE STRUCTURE (Maximum 5 Files)

```
BUSINESS CARD READER/
├── src/
│   ├── card_processor.py       # LLM vision extraction (Anthropic/Gemini)
│   ├── account_matcher.py      # Fuzzy matching to accounts CSV
│   ├── contact_manager.py      # Google Contacts CRUD operations
│   ├── email_monitor.py        # Gmail monitoring (reuse from expense automation)
│   └── main.py                 # Orchestration + async monitoring loop
├── config/
│   └── service-account.json    # Google service account (reuse from expense)
├── .env                        # API keys (reuse from expense)
├── gmail_token.json            # OAuth token (reuse from expense)
└── README.md
```

## TESTING REQUIREMENTS - NO SPRAWL

**FORBIDDEN:**
- Creating test folders
- Generating fake business card images
- Building test infrastructure
- Mock data generation

**ALLOWED:**
- Test with actual business card photos only
- Maximum 3 test functions per file
- Print extracted data and verify manually

**Testing Pattern:**
```python
# test_card_processor.py
def test_extract_card():
    with open("sample_card.jpg", "rb") as f:
        image_bytes = f.read()
    
    card_data = extract_card_data(image_bytes)
    print(f"Name: {card_data.name}")
    print(f"Company: {card_data.company}")
    # Manually verify output looks correct
```

## IMPLEMENTATION ORDER

1. **First**: LLM vision extraction (card image → structured data)
2. **Second**: Google Contacts CRUD (create, update, search by name)
3. **Third**: Account matching (fuzzy company + address matching)
4. **Fourth**: Musical Chairs logic (detect when person switched companies)
5. **Fifth**: Email monitoring (integrate with existing email_monitor.py)

## VALIDATION GATES

Before moving to next step:
- [ ] LLM extracts data from sample business card accurately
- [ ] Fuzzy matching finds correct account from CSV
- [ ] Google Contacts API works (create, search, update)
- [ ] Musical Chairs correctly updates when person switches companies
- [ ] Duplicate cards are detected and skipped
- [ ] Confirmation emails include all required info
- [ ] No forbidden libraries used

## ERROR HANDLING

### When LLM Extraction Fails:
1. Try fallback provider (Anthropic → Gemini)
2. If both fail, email user: "Could not read card, please resend clearer photo"
3. Log error but don't crash
4. Mark email as read anyway

### When Account Matching is Ambiguous:
1. If 2+ accounts match with similar confidence, email user with options
2. User replies with correct account name
3. System re-processes with manual override

### When Google Contacts API Fails:
1. Retry once after 5 seconds
2. If still fails, email user: "Temporary issue with Google Contacts, will retry later"
3. Queue card for retry (store in local JSON temporarily)

## SUCCESS METRICS

- Process 20 cards without crashing
- 90%+ LLM extraction accuracy on clear cards
- 85%+ account matching accuracy
- Correctly update contacts when person switches companies (0 duplicates per name)
- All contacts sync to phone via Google Contacts
- Email confirmations sent within 10 seconds of card receipt
- Zero modifications to accounts CSV (read-only)

## DEPLOYMENT

### Run as Background Service:
```bash
# Start monitoring (same pattern as expense automation)
python src/main.py
```

### Reuse Existing Infrastructure:
- Same Gmail OAuth token (gmail_token.json)
- Same service account (service-account.json)
- Same .env file (ANTHROPIC_API_KEY, GOOGLE_AI_API_KEY)
- Same monitoring pattern (asyncio event loop)