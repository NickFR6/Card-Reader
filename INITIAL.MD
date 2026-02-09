# Business Card Reader System - Initial Requirements

## FEATURE:
Build a Python business card reader system that monitors waterstoneexpenses@gmail.com and automatically creates/updates Google Contacts with business card information. The system must:

1. **Monitor email account with intelligent card detection:**
   - Check waterstoneexpenses@gmail.com for new emails with image attachments
   - Support JPG, PNG, PDF formats for business cards
   - Process multiple cards in a single email
   - Use LLM vision (Claude/Gemini) for reliable text extraction
   - Extract: Name, Title, Company, Address, Phone, Email, LinkedIn (if present)

2. **Match contacts to existing accounts using two-factor verification:**
   - Load account list from Google Sheets CSV: "WATERSTONE ACCOUNTS 2025"
   - Match by Company Name + Address (two-factor verification)
   - Use fuzzy matching with 80%+ confidence threshold for auto-linking
   - If match found → Tag contact with account name in custom field
   - If no match → Store contact with "Unlinked Account" status
   - If confidence <80% → Email user for manual confirmation

3. **Smart contact management with "Musical Chairs" handling:**
   - Check if contact NAME already exists in Google Contacts
   - **Same person, same company** → Skip (duplicate)
   - **Same person, different company** → Update contact (they switched jobs)
   - **New person, existing account** → Create contact, link to account
   - **New person, unknown company** → Create contact, mark "Unlinked"
   - Prevents duplicate contacts per person (one record per name)

4. **Google Contacts integration with custom fields:**
   - Store standard contact info: Name, Title, Company, Phone, Email, Address
   - Custom field "Account": Matched account name from CSV
   - Custom field "AccountStatus": "Linked" / "Unlinked" / "Needs Review"
   - Custom field "DateAdded": Card scan date
   - Automatically syncs with user's phone via Google Contacts

5. **Email-based workflow with confirmations:**
   - User emails card photos to waterstoneexpenses@gmail.com
   - System processes immediately (no batch queuing)
   - Send confirmation email with extracted data and account match status
   - Include "Reply WRONG ACCOUNT" option for manual correction
   - Mark processed emails as read

## EXAMPLES:
Create these example files to show exact patterns:

- `examples/extract_card_with_llm.py` - Shows LLM vision extraction from business card image
- `examples/fuzzy_account_match.py` - Shows company name + address matching logic with confidence scores
- `examples/google_contacts_crud.py` - Shows create/update/search operations in Google Contacts API
- `examples/musical_chairs_update.py` - Shows logic for detecting when person changed companies

## CONFIGURATION DATA:

### Google Sheets Account List:
- **CSV File**: Attached "WATERSTONE ACCOUNTS 2025 WATERSTONE 2025 ACCOUNT LIST 8.27.25.csv"
- **Key columns for matching**:
  - Company Name column
  - Address column (for showroom/location matching)
- **Read-only access**: App never modifies this CSV

### Google Contacts Configuration:
- **Storage**: User's Google Contacts (syncs to phone automatically)
- **Custom fields**:
  - `Account` (text): Matched account name from CSV
  - `AccountStatus` (text): "Linked" / "Unlinked" / "Needs Review"
  - `DateAdded` (date): When card was processed
  - `CardSource` (text): "Email" for audit trail

### Email Configuration:
- **Monitored email**: waterstoneexpenses@gmail.com (same as expense automation)
- **Service account file**: config/service-account.json (already exists from expense automation)

### API Keys (use existing .env file):
- **ANTHROPIC_API_KEY**: (already configured)
- **GOOGLE_AI_API_KEY**: (already configured - fallback for Gemini)
- **Reuse existing Gmail OAuth token**: gmail_token.json

### File Paths:
- **Account CSV**: Load from Google Sheets or local cached copy
- **Examples folder**: Include sample business card images for testing

## DATA FLOW:

```
Email arrives with card image(s)
    ↓
For each image attachment:
    ↓
LLM Vision extracts:
  - Name: "John Smith"
  - Title: "Sales Manager"
  - Company: "ABC Tile Company"
  - Address: "123 Main St, Dallas, TX"
  - Phone: "(555) 123-4567"
  - Email: "john@abctile.com"
    ↓
Account Matching (Company + Address):
  - Load CSV: Find rows matching company name
  - Check address field for location match
  - Calculate confidence score (fuzzy string matching)
    ↓
    ├─ Confidence ≥80% → Auto-link to account
    ├─ Confidence 60-79% → Email user for confirmation
    ├─ No match → Mark as "Unlinked"
    ↓
Google Contacts Check (by Name):
  - Search for existing contact with same name
    ↓
    ├─ Not found → Create new contact
    ├─ Found, same company → Skip (duplicate)
    ├─ Found, different company → Update (person moved)
    ↓
Save to Google Contacts:
  - Standard fields: Name, Title, Company, etc.
  - Custom fields: Account, AccountStatus, DateAdded
    ↓
Send confirmation email:
  - Subject: "Business Card Processed - John Smith"
  - Body: Extracted data + account match status
  - Option to reply "WRONG ACCOUNT" for correction
    ↓
Mark email as read
```

## MATCHING LOGIC DETAILS:

### Two-Factor Account Matching:
```python
def match_account(card_company: str, card_address: str, accounts_csv: list) -> dict:
    """
    Match business card to account using company name + address.
    
    Returns:
        {
            "account_name": "ABC Tile Company",
            "confidence": 0.92,
            "matched_by": "company_and_address",
            "status": "auto_linked"  # or "needs_review" or "unlinked"
        }
    """
    # Step 1: Find company name matches (fuzzy)
    # Step 2: Among matches, check address proximity
    # Step 3: Calculate combined confidence score
    # Step 4: Return best match if confidence ≥ 80%
```

### Musical Chairs Contact Update:
```python
def update_or_create_contact(extracted_data: dict, existing_contacts: list) -> str:
    """
    Handle contact creation/update with job-hopping logic.
    
    Rules:
    - Same name, same company → Skip (duplicate)
    - Same name, different company → Update (they moved)
    - New name → Create new contact
    
    Returns: "created" | "updated" | "skipped"
    """
```

## OTHER CONSIDERATIONS:

- **Critical**: Use only approved libraries from expense automation rules:
  - LLM: anthropic, google-generativeai
  - Google APIs: google-auth, google-auth-oauthlib, google-api-python-client
  - Core: pandas (for CSV), requests, re, os, datetime
  - NO pytesseract, NO paid OCR services
  
- **Code structure**: Maximum 5 Python files (following expense automation pattern)
  - card_processor.py (LLM extraction)
  - account_matcher.py (CSV matching logic)
  - contact_manager.py (Google Contacts CRUD)
  - email_monitor.py (Gmail monitoring - reuse from expense automation)
  - main.py (orchestration)

- **Reuse existing infrastructure**:
  - Same Gmail service account and OAuth token
  - Same email monitoring pattern from expense automation
  - Same .env file for API keys

- **Error handling**:
  - If LLM extraction fails → Try fallback provider (Anthropic → Gemini)
  - If card image is blurry → Email user: "Could not read card, please resend clearer photo"
  - If account matching is ambiguous → Email user with options
  - Never crash on bad input, always log and continue

- **Privacy & Security**:
  - All contacts stored in user's personal Google Contacts
  - No local database or file storage of contact data
  - CSV is read-only, never modified by app
  - Service account has minimal permissions (Gmail + Contacts + Sheets read)

- **Testing approach** (following anti-sprawl rules):
  - NO test folder creation
  - NO mock data generation
  - Test with actual business card images only
  - Maximum 3 test functions per file

- **Future considerations**:
  - Easy to add web interface later (FastAPI wrapper)
  - Could support bulk card upload via Drive folder
  - Could generate account reports "Show all contacts from Account X"

## SUCCESS CRITERIA:

1. Monitor waterstoneexpenses@gmail.com continuously without crashing
2. Extract card data with 90%+ accuracy using LLM vision
3. Match cards to accounts with 80%+ confidence threshold
4. Handle person job-hopping correctly (update, don't duplicate)
5. Store contacts in Google Contacts with custom account fields
6. Sync automatically with user's phone via Google Contacts
7. Send confirmation emails for each processed card
8. Process multiple cards in one email correctly
9. Never modify the accounts CSV file
10. Reuse existing expense automation infrastructure (OAuth, service account, monitoring)

## VALIDATION GATES:

Before moving to next step:
- [ ] LLM extraction works with sample business card
- [ ] Fuzzy matching correctly identifies account from CSV
- [ ] Google Contacts API can create/update/search contacts
- [ ] Musical Chairs logic correctly updates when person switches companies
- [ ] Email confirmation includes all required information
- [ ] System handles duplicate cards gracefully (skips)
- [ ] No forbidden libraries used (OCR, HTML parsers, etc.)

## MONITORING & MAINTENANCE:

- **Logging**: Log all card processing events (extracted, matched, created/updated)
- **Email notifications**: Confirm every card processed
- **Error alerts**: Email user if extraction or matching fails
- **No cleanup needed**: Google Contacts is the permanent storage (no 3-month deletion like expense receipts)