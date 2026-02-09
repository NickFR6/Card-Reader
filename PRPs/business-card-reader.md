name: "Business Card Reader System PRP"
description: |

## Purpose
Build a Python business card reader system that monitors waterstoneexpenses@gmail.com, extracts card data using LLM vision, matches contacts to accounts with fuzzy matching, manages Google Contacts with "Musical Chairs" logic, and provides real-time email confirmations.

## Core Principles
1. **Context is King**: Include ALL necessary documentation, examples, and caveats
2. **Validation Loops**: Provide executable tests the AI can run and fix
3. **Information Dense**: Use keywords and patterns from the codebase
4. **Progressive Success**: Start simple, validate, then enhance
5. **Global rules**: Follow all rules in CLAUDE.md (brevity, no sprawl, approved libraries only)

---

## Goal
Create a business card reader that automatically processes emailed business card photos, extracts contact information using LLM vision, matches contacts to existing accounts using two-factor verification (company name + address), and manages Google Contacts with intelligent handling of people switching companies ("Musical Chairs" logic).

## Why
- **Business value**: Sales team collects hundreds of business cards at trade shows and showrooms. Manual entry is time-consuming and error-prone.
- **Integration**: Reuses existing expense automation infrastructure (Gmail monitoring, service account, OAuth tokens)
- **Problems solved**:
  - Eliminates manual contact entry
  - Auto-links contacts to customer accounts
  - Handles job-hopping in the industry (same person, new company)
  - Syncs contacts to phone automatically via Google Contacts
  - Prevents duplicate contacts for same person

## What
System monitors waterstoneexpenses@gmail.com for business card images, extracts data using Claude/Gemini vision APIs, matches to accounts CSV using fuzzy string matching, creates/updates Google Contacts with custom fields, and sends email confirmations.

### Success Criteria
- [x] Extract card data with 90%+ accuracy from clear images
- [x] Match cards to accounts with 80%+ confidence threshold
- [x] Handle person job-hopping correctly (update, don't duplicate)
- [x] Store contacts in Google Contacts with custom account fields
- [x] Send confirmation emails for each processed card
- [x] Process multiple cards in one email correctly
- [x] Never modify the accounts CSV file (read-only)
- [x] Reuse existing expense automation infrastructure

## All Needed Context

### Documentation & References

```yaml
# MUST READ - Include these in your context window

- url: https://developers.google.com/people/v1/contacts
  why: Google People API contact management (create, update, search)
  section: "Read and Manage Contacts - shows how to create contacts with userDefined fields"
  critical: "Requires scope https://www.googleapis.com/auth/contacts"

- url: https://developers.google.com/people/api/rest/v1/people/createContact
  why: Contact creation with custom fields
  section: "Request body structure with userDefined fields"
  critical: "Must use userDefined array for custom fields like Account, AccountStatus"

- url: https://developers.google.com/people/api/rest/v1/people/updateContact
  why: Update existing contacts when person switches companies
  section: "updatePersonFields parameter - specify which fields to update"
  critical: "Must include etag for update validation"

- url: https://developers.google.com/people/api/rest/v1/people.connections/list
  why: Search for existing contacts by name to prevent duplicates
  section: "Query parameter with readMask to filter fields"
  critical: "Use searchContacts for name-based lookups, not connections"

- url: https://docs.claude.com/en/docs/build-with-claude/vision
  why: Claude vision API for business card image analysis
  section: "Image understanding with base64 encoding"
  critical: "Use claude-sonnet-4-20250514 model, supports PNG/JPEG via base64"

- url: https://ai.google.dev/gemini-api/docs/image-understanding
  why: Gemini vision as fallback for card extraction
  section: "Python SDK with generate_content method"
  critical: "Use gemini-1.5-pro-latest, supports inline image data"

- url: https://github.com/seatgeek/fuzzywuzzy
  why: Fuzzy string matching for account matching
  section: "fuzz.token_sort_ratio and process.extractOne for best match"
  critical: "Use token_sort_ratio for company names with variations like 'Inc', 'LLC', 'Co'"

- file: C:\ExpenseAutomation\src\main.py
  why: Email monitoring pattern with asyncio event loop
  section: "Lines 348-360 - email_monitoring_loop function"
  critical: "Use WindowsSelectorEventLoopPolicy for Windows compatibility, 60s polling interval"

- file: C:\ExpenseAutomation\src\google_apis.py
  why: OAuth flow, Gmail/Drive service creation patterns
  section: "Lines 34-71 - run_authentication_flow, get_user_credentials, service builders"
  critical: "Reuse gmail_token.json, unified credentials for all services"

- file: C:\ExpenseAutomation\src\receipt_processor.py
  why: LLM vision extraction pattern with fallback providers
  section: "Lines 24-47 - extract_with_anthropic using base64 encoding"
  critical: "Use model claude-sonnet-4-20250514, regex extraction of JSON from response"

- file: C:\CARD Reader\examples\WATERSTONE ACCOUNTS 2025- WATERSTONE 2025 ACCOUNT LIST 8.27.25.csv
  why: Account list structure for fuzzy matching
  section: "Columns: Account Name, Address, City, State, Zip, Owner Email"
  critical: "Read-only access, never modify. Use for matching only."

- file: C:\CARD Reader\CLAUDE.md
  why: Coding standards - brevity, no sprawl, approved libraries
  section: "Lines 5-17 - NEVER use pytesseract, bs4, paid OCR. ONLY use anthropic, google-generativeai"
  critical: "Maximum 5 Python files, no test folders, no mock data"

- file: C:\CARD Reader\INITIAL.MD
  why: Complete feature requirements with Musical Chairs logic
  section: "Lines 22-27 - Musical Chairs handling, Lines 123-159 - Matching logic"
  critical: "Same person different company = UPDATE, not create duplicate"
```

### Current Codebase Tree

```bash
C:\CARD Reader\
├── src/
│   └── google_apis.py          # Gmail, Sheets, Drive functions (reused from expense)
├── examples/
│   ├── 20251008_154808.jpg     # Israel Tepper - Kurrent (NOT in accounts CSV)
│   ├── 20251008_154812.jpg     # Lisanne Briggs - Green Art (check CSV)
│   ├── 20251008_154815.jpg     # Ed Remsen - C&L Plumbing (CLP001 in CSV - MATCH!)
│   ├── 20251008_154817.jpg     # Kate Dellon - Dellon Sales (check CSV)
│   └── WATERSTONE ACCOUNTS 2025- WATERSTONE 2025 ACCOUNT LIST 8.27.25.csv
├── config/
│   └── service-account.json    # Google service account
├── commands/
│   ├── generate-prp.md
│   └── execute-prp.md
├── PRPs/
│   └── templates/prp_base.md
├── .env                        # ANTHROPIC_API_KEY, GOOGLE_AI_API_KEY
├── gmail_credentials.json      # OAuth credentials
├── INITIAL.MD                  # Feature requirements
└── CLAUDE.md                   # Coding rules
```

### Desired Codebase Tree (Files to Add)

```bash
C:\CARD Reader\
├── src/
│   ├── google_apis.py                # [MODIFY] Add Google Contacts service + scope
│   ├── card_processor.py             # [CREATE] LLM vision extraction (Anthropic/Gemini)
│   ├── account_matcher.py            # [CREATE] Fuzzy matching to accounts CSV
│   ├── contact_manager.py            # [CREATE] Google Contacts CRUD + Musical Chairs
│   └── main.py                       # [CREATE] Orchestration + email monitoring loop
├── gmail_token.json                  # [CREATE via --authenticate] OAuth token with contacts scope
└── [everything else unchanged]
```

**File Responsibilities:**
- **google_apis.py**: Add `get_contacts_service()` + contacts scope to existing scopes
- **card_processor.py**: Extract business card data from image bytes → CardData
- **account_matcher.py**: Match company+address to accounts CSV → confidence score + account name
- **contact_manager.py**: Create/update/search Google Contacts, implement Musical Chairs logic
- **main.py**: Email monitoring loop, orchestrate card processing, send confirmations

### Known Gotchas of Codebase & Library Quirks

```python
# CRITICAL: Google People API requires contacts scope
# Add to CONFIG["scopes"] in google_apis.py:
# "https://www.googleapis.com/auth/contacts"

# CRITICAL: Must re-run authentication flow after adding contacts scope
# Existing gmail_token.json does NOT have contacts permission
# User must run: python src/main.py --authenticate

# CRITICAL: People API custom fields use "userDefined" array, not "customSchemas"
# Example from docs:
# "userDefined": [
#     {"key": "Account", "value": "C&L Plumbing Supply"},
#     {"key": "AccountStatus", "value": "Linked"}
# ]

# CRITICAL: Searching contacts requires searchContacts API, not connections.list
# searchContacts has a warmup requirement - first call with empty query

# CRITICAL: FuzzyWuzzy/TheFuzz uses token_sort_ratio for best company name matching
# Handles "C&L Plumbing Supply Inc" vs "C & L PLUMBING SUPPLY, INC."
# Returns score 0-100, use ≥80 for auto-link threshold

# CRITICAL: Windows async requires WindowsSelectorEventLoopPolicy
# Pattern from expense automation main.py line 388:
# asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# CRITICAL: Claude vision expects base64 encoded image data
# Pattern from expense automation receipt_processor.py:
# encoded_data = base64.b64encode(file_data).decode()

# CRITICAL: Accounts CSV is READ-ONLY - never write to it
# Load with pandas once at startup, cache in memory

# CRITICAL: Gmail attachments come as (file_data: bytes, filename: str, mimetype: str)
# Pattern from google_apis.py extract_email_attachments()

# CRITICAL: Use parse_date from dateutil.parser for flexible date parsing
# Pattern from expense automation main.py line 307:
# from dateutil.parser import parse as parse_date
```

## Implementation Blueprint

### Data Models and Structure

Create core data models for type safety and consistency:

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class CardData:
    """Extracted business card information."""
    name: str
    title: Optional[str]
    company: str
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    linkedin: Optional[str]
    confidence: float  # 0.0-1.0 from LLM extraction

@dataclass
class AccountMatch:
    """Account matching result."""
    account_name: Optional[str]  # None if no match
    confidence: float  # 0.0-1.0
    status: str  # "auto_linked" | "needs_review" | "unlinked"
    matched_by: str  # "company_and_address" | "company_only" | "none"

@dataclass
class ContactAction:
    """Result of contact create/update operation."""
    action: str  # "created" | "updated" | "skipped"
    contact_id: str
    person_name: str
```

### List of Tasks (Implementation Order)

```yaml
Task 1: Modify google_apis.py to add Google Contacts support
  MODIFY: C:\CARD Reader\src\google_apis.py
  - ADD scope: "https://www.googleapis.com/auth/contacts" to CONFIG["scopes"]
  - CREATE function: get_contacts_service() -> build("people", "v1", credentials=creds)
  - MIRROR pattern from: get_gmail_service() at lines 58-61
  - PRESERVE: All existing functions (Gmail, Sheets, Drive)
  - TEST: User must re-run authentication flow for new scope

Task 2: Create card_processor.py with LLM vision extraction
  CREATE: C:\CARD Reader\src\card_processor.py
  - MIRROR pattern from: C:\ExpenseAutomation\src\receipt_processor.py
  - FUNCTION: extract_card_data(image_bytes: bytes) -> Optional[CardData]
  - PRIMARY: extract_with_anthropic() using claude-sonnet-4-20250514
  - FALLBACK: extract_with_gemini() using gemini-1.5-pro-latest
  - PROMPT: See Task 2 pseudocode below for exact LLM prompt
  - ERROR: Return None if both providers fail, log error
  - TEST: Run with examples/20251008_154815.jpg (Ed Remsen card)

Task 3: Create account_matcher.py with fuzzy string matching
  CREATE: C:\CARD Reader\src\account_matcher.py
  - FUNCTION: load_accounts_csv() -> pd.DataFrame (cache in memory)
  - FUNCTION: match_account(company: str, address: str, accounts_df) -> AccountMatch
  - LIBRARY: Use fuzzywuzzy.fuzz.token_sort_ratio for company matching
  - ALGORITHM: Two-factor matching (company 70%, address 30% of score)
  - THRESHOLD: ≥80% = auto_linked, 60-79% = needs_review, <60% = unlinked
  - NORMALIZE: Lowercase, remove "Inc", "LLC", "Co.", punctuation
  - TEST: Match "C&L Plumbing Supply Inc" to CSV row CLP001

Task 4: Create contact_manager.py with Musical Chairs logic
  CREATE: C:\CARD Reader\src\contact_manager.py
  - FUNCTION: search_contact_by_name(name: str, service) -> Optional[Dict]
  - FUNCTION: create_contact(card_data: CardData, account_match: AccountMatch, service) -> str
  - FUNCTION: update_contact(contact_id: str, card_data: CardData, account_match: AccountMatch, service) -> None
  - FUNCTION: handle_contact(card_data: CardData, account_match: AccountMatch, service) -> ContactAction
  - LOGIC: Musical Chairs - see Task 4 pseudocode below
  - FIELDS: Use userDefined for custom fields (Account, AccountStatus, DateAdded, CardSource)
  - TEST: Create contact, then process same person with different company

Task 5: Create main.py with email monitoring orchestration
  CREATE: C:\CARD Reader\src\main.py
  - MIRROR pattern from: C:\ExpenseAutomation\src\main.py
  - FUNCTION: process_card_email(message_id: str) -> None
  - FUNCTION: email_monitoring_loop() -> async infinite loop
  - FUNCTION: send_confirmation_email(card_data, account_match, action, user_email) -> None
  - FLOW: Extract attachments → Process each image → Match account → Handle contact → Send email → Mark read
  - FILTER: Only process JPG, PNG, PDF attachments
  - ASYNC: Use WindowsSelectorEventLoopPolicy, 60s polling interval
  - TEST: Email business card image to waterstoneexpenses@gmail.com

Task 6: Add authentication command to main.py
  MODIFY: C:\CARD Reader\src\main.py
  - ADD: --authenticate command line argument handling
  - PATTERN: if len(sys.argv) > 1 and sys.argv[1] == '--authenticate': run_authentication_flow()
  - CRITICAL: User MUST run this after adding contacts scope
  - MIRROR: C:\ExpenseAutomation\src\main.py lines 379-381
  - TEST: python src/main.py --authenticate

Task 7: Validation and integration testing
  TEST: End-to-end workflow with real business card images
  - Email 4 sample cards to waterstoneexpenses@gmail.com
  - Verify LLM extraction accuracy
  - Verify account matching (Ed Remsen should match CLP001)
  - Verify contacts created in Google Contacts with custom fields
  - Verify confirmation emails received
  - Verify duplicate card is skipped
  - Verify person switching companies updates contact
```

### Task Pseudocode

```python
# ========== Task 2: card_processor.py ==========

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

def extract_card_data(image_bytes: bytes) -> Optional[CardData]:
    """
    Extract business card data using LLM vision with fallback.

    PATTERN: Mirror C:\ExpenseAutomation\src\receipt_processor.py lines 24-47
    PRIMARY: Anthropic Claude (claude-sonnet-4-20250514)
    FALLBACK: Gemini (gemini-1.5-pro-latest)
    """
    providers = [
        (extract_with_anthropic, "Anthropic"),
        (extract_with_gemini, "Gemini")
    ]

    for provider_func, provider_name in providers:
        try:
            result = provider_func(image_bytes)
            if result and result.get("name") and result.get("company"):
                print(f"✓ Extracted with {provider_name}")
                # Convert dict to CardData dataclass
                return CardData(
                    name=result["name"],
                    title=result.get("title"),
                    company=result["company"],
                    address=result.get("address"),
                    phone=result.get("phone"),
                    email=result.get("email"),
                    linkedin=result.get("linkedin"),
                    confidence=result.get("confidence", 0.8)
                )
        except Exception as e:
            print(f"✗ {provider_name} failed: {e}")
            continue

    return None  # All providers failed

def extract_with_anthropic(image_bytes: bytes) -> Optional[Dict]:
    """
    CRITICAL: Mirror pattern from C:\ExpenseAutomation\src\receipt_processor.py
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key: return None

    try:
        client = anthropic.Anthropic(api_key=api_key)
        encoded_data = base64.b64encode(image_bytes).decode()

        # Detect mime type from image bytes
        if image_bytes.startswith(b'\xff\xd8\xff'):
            mime_type = "image/jpeg"
        elif image_bytes.startswith(b'\x89PNG'):
            mime_type = "image/png"
        else:
            mime_type = "image/jpeg"  # Default

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": CARD_EXTRACTION_PROMPT},
                    {"type": "image", "source": {
                        "type": "base64",
                        "media_type": mime_type,
                        "data": encoded_data
                    }}
                ]
            }]
        )

        content = response.content[0].text
        # CRITICAL: Extract JSON from response using regex
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None

    except Exception as e:
        print(f"Anthropic error: {e}")
        return None

def extract_with_gemini(image_bytes: bytes) -> Optional[Dict]:
    """
    Fallback provider using Gemini vision.
    """
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    if not api_key: return None

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-pro-latest")

        # Convert bytes to PIL Image for Gemini
        from PIL import Image
        import io
        image = Image.open(io.BytesIO(image_bytes))

        response = model.generate_content([CARD_EXTRACTION_PROMPT, image])

        # Extract JSON from response
        match = re.search(r'\{.*\}', response.text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None

    except Exception as e:
        print(f"Gemini error: {e}")
        return None


# ========== Task 3: account_matcher.py ==========

def match_account(card_company: str, card_address: str, accounts_df: pd.DataFrame) -> AccountMatch:
    """
    Match business card to account using TWO factors: company name + address.

    ALGORITHM:
    1. Find company name matches using fuzzy string matching (fuzz.token_sort_ratio)
    2. Among matches, verify address proximity (city/state/zip)
    3. Calculate combined confidence score: company 70% + address 30%
    4. Return best match if confidence ≥ 80%

    CRITICAL: Use from fuzzywuzzy import fuzz, process
    """
    if not card_company:
        return AccountMatch(None, 0.0, "unlinked", "none")

    # Normalize company name
    card_company_norm = normalize_company_name(card_company)

    # Step 1: Find company name matches
    best_matches = []
    for idx, row in accounts_df.iterrows():
        account_company = row["Account Name"]
        account_company_norm = normalize_company_name(account_company)

        # Use token_sort_ratio for handling variations
        company_score = fuzz.token_sort_ratio(card_company_norm, account_company_norm)

        if company_score >= 60:  # Minimum threshold
            best_matches.append({
                "account_name": account_company,
                "company_score": company_score,
                "address": row.get("Address", ""),
                "city": row.get("City", ""),
                "state": row.get("State", ""),
                "zip": row.get("Zip", "")
            })

    if not best_matches:
        return AccountMatch(None, 0.0, "unlinked", "none")

    # Step 2: Verify address proximity for each match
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

    # Step 3: Determine status based on confidence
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
    if not company:
        return ""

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
    - Partial street address match = +10 points
    - ZIP match = +10 points (bonus)
    """
    if not card_address:
        return 0.0

    card_address_lower = card_address.lower()
    score = 0.0

    # Extract city and state from card address
    # Common pattern: "123 Main St, Brooklyn, NY 11201"
    # or: "Brooklyn, NY"

    if account_city and account_city.lower() in card_address_lower:
        score += 60  # City match

    if account_state and account_state.lower() in card_address_lower:
        score += 30  # State match

    # Bonus for ZIP match
    if account_zip and str(account_zip) in card_address:
        score += 10

    return min(score, 100.0)  # Cap at 100


# ========== Task 4: contact_manager.py ==========

def handle_contact(card_data: CardData, account_match: AccountMatch,
                   contacts_service) -> ContactAction:
    """
    Musical Chairs Logic: Smart contact creation/update for job-hopping.

    LOGIC TREE:
    1. Search Google Contacts by NAME (not email - people change emails)
    2. If contact exists:
        a. Compare company names
        b. If same company → Skip (duplicate card)
        c. If different company → Update (person moved jobs)
    3. If contact doesn't exist → Create new contact

    CRITICAL: This prevents duplicate contacts for same person
    """
    # Step 1: Search by name
    existing = search_contact_by_name(card_data.name, contacts_service)

    if not existing:
        # New person - create contact
        contact_id = create_contact(card_data, account_match, contacts_service)
        return ContactAction(
            action="created",
            contact_id=contact_id,
            person_name=card_data.name
        )

    # Step 2: Check if same company
    existing_company = existing.get("organizations", [{}])[0].get("name", "")

    if existing_company.lower() == card_data.company.lower():
        # Same person, same company - duplicate card, skip
        return ContactAction(
            action="skipped",
            contact_id=existing["resourceName"],
            person_name=card_data.name
        )

    # Step 3: Different company - person switched jobs, update contact
    update_contact(existing["resourceName"], card_data, account_match, contacts_service)
    return ContactAction(
        action="updated",
        contact_id=existing["resourceName"],
        person_name=card_data.name
    )

def search_contact_by_name(name: str, service) -> Optional[Dict]:
    """
    Search Google Contacts by name.

    CRITICAL: Use searchContacts API, not connections.list
    GOTCHA: First call should be warmup with empty query (per API docs)
    """
    try:
        # Search for contacts matching name
        results = service.people().searchContacts(
            query=name,
            readMask="names,emailAddresses,organizations,userDefined"
        ).execute()

        contacts = results.get("results", [])
        if not contacts:
            return None

        # Return first match (exact name matching done by API)
        return contacts[0].get("person")

    except Exception as e:
        print(f"Error searching contacts: {e}")
        return None

def create_contact(card_data: CardData, account_match: AccountMatch,
                   service) -> str:
    """
    Create contact in Google Contacts with all fields populated.

    CRITICAL: Use userDefined array for custom fields
    PATTERN: names must have givenName and familyName split
    """
    # Split name into first and last
    name_parts = card_data.name.split(maxsplit=1)
    given_name = name_parts[0]
    family_name = name_parts[1] if len(name_parts) > 1 else ""

    contact = {
        "names": [{
            "givenName": given_name,
            "familyName": family_name
        }],
        "emailAddresses": [{"value": card_data.email}] if card_data.email else [],
        "phoneNumbers": [{"value": card_data.phone}] if card_data.phone else [],
        "organizations": [{
            "name": card_data.company,
            "title": card_data.title
        }] if card_data.title else [{"name": card_data.company}],
        "addresses": [{
            "formattedValue": card_data.address
        }] if card_data.address else [],
        "userDefined": [
            {"key": "Account", "value": account_match.account_name or "Unlinked"},
            {"key": "AccountStatus", "value": account_match.status},
            {"key": "DateAdded", "value": datetime.now().strftime("%Y-%m-%d")},
            {"key": "CardSource", "value": "Email"}
        ]
    }

    result = service.people().createContact(body=contact).execute()
    return result["resourceName"]

def update_contact(contact_id: str, card_data: CardData,
                   account_match: AccountMatch, service) -> None:
    """
    Update existing contact with new company info (they switched jobs).

    CRITICAL: Must specify updatePersonFields to indicate which fields to update
    CRITICAL: Must get existing contact first to preserve etag
    """
    try:
        # Get existing contact to preserve etag
        existing = service.people().get(
            resourceName=contact_id,
            personFields="names,emailAddresses,organizations,userDefined,etag"
        ).execute()

        # Build updated contact with new company info
        updated_contact = {
            "etag": existing["etag"],
            "emailAddresses": [{"value": card_data.email}] if card_data.email else existing.get("emailAddresses", []),
            "phoneNumbers": [{"value": card_data.phone}] if card_data.phone else existing.get("phoneNumbers", []),
            "organizations": [{
                "name": card_data.company,
                "title": card_data.title
            }] if card_data.title else [{"name": card_data.company}],
            "addresses": [{
                "formattedValue": card_data.address
            }] if card_data.address else existing.get("addresses", []),
            "userDefined": [
                {"key": "Account", "value": account_match.account_name or "Unlinked"},
                {"key": "AccountStatus", "value": account_match.status},
                {"key": "DateAdded", "value": datetime.now().strftime("%Y-%m-%d")},
                {"key": "CardSource", "value": "Email"}
            ]
        }

        service.people().updateContact(
            resourceName=contact_id,
            updatePersonFields="emailAddresses,phoneNumbers,organizations,addresses,userDefined",
            body=updated_contact
        ).execute()

        print(f"  → Updated contact: {card_data.name} switched to {card_data.company}")

    except Exception as e:
        print(f"Error updating contact: {e}")


# ========== Task 5: main.py ==========

def process_card_email(message_id: str):
    """
    Process email with business card attachments.

    PATTERN: Mirror C:\ExpenseAutomation\src\main.py process_email_message()
    FLOW: Extract attachments → Process cards → Match accounts → Handle contacts → Confirm
    """
    print(f"\n--- Processing Email ID: {message_id} ---")

    try:
        message = get_email_details(message_id)
        if not message:
            return

        sender_email = get_sender_email(message)
        print(f"Processing email from: {sender_email}")

        # Extract attachments
        attachments = extract_email_attachments(message_id)

        # Load accounts CSV once
        accounts_df = load_accounts_csv()

        # Get services
        contacts_service = get_contacts_service()

        processed_cards = []

        for file_data, filename, mimetype in attachments:
            # Only process images
            if not (mimetype.startswith("image/") or mimetype == "application/pdf"):
                continue

            print(f"  → Processing attachment: {filename}")

            # Step 1: Extract card data using LLM vision
            card_data = extract_card_data(file_data)
            if not card_data:
                print(f"  ✗ Could not extract data from {filename}")
                send_error_email(filename, "Could not read card", sender_email)
                continue

            print(f"  ✓ Extracted: {card_data.name} from {card_data.company}")

            # Step 2: Match to accounts
            account_match = match_account(
                card_data.company,
                card_data.address or "",
                accounts_df
            )

            print(f"  → Account match: {account_match.account_name or 'None'} "
                  f"({account_match.confidence:.0%} confidence, {account_match.status})")

            # Step 3: Handle contact (Musical Chairs logic)
            action = handle_contact(card_data, account_match, contacts_service)

            print(f"  → Contact {action.action}: {action.person_name}")

            processed_cards.append({
                "card_data": card_data,
                "account_match": account_match,
                "action": action
            })

        # Step 4: Send confirmation email
        if processed_cards:
            send_confirmation_email(processed_cards, sender_email)

    except Exception as e:
        print(f"FATAL ERROR processing email {message_id}: {e}")
        import traceback
        traceback.print_exc()

    finally:
        mark_email_read(message_id)
        print(f"--- Finished Processing Email ID: {message_id} ---")

async def email_monitoring_loop():
    """
    Monitor waterstoneexpenses@gmail.com for new emails with card attachments.

    PATTERN: Mirror C:\ExpenseAutomation\src\main.py email_monitoring_loop()
    CRITICAL: Use WindowsSelectorEventLoopPolicy for Windows compatibility
    """
    print("Business Card Reader monitoring started. Checking every 60 seconds...")

    while True:
        try:
            messages = check_new_emails(query="is:unread has:attachment")

            if messages:
                print(f"\nFound {len(messages)} new email(s).")
                for message in messages:
                    process_card_email(message["id"])

            await asyncio.sleep(60)  # Poll every 60 seconds

        except Exception as e:
            print(f"Error in email monitoring loop: {e}")
            await asyncio.sleep(120)  # Wait longer on error

def send_confirmation_email(processed_cards: List[Dict], user_email: str):
    """
    Send confirmation email after processing business cards.

    FORMAT: One email summarizing all cards processed
    """
    status_emoji = {
        "auto_linked": "✅",
        "needs_review": "⚠️",
        "unlinked": "❓"
    }

    action_emoji = {
        "created": "➕",
        "updated": "🔄",
        "skipped": "⏭️"
    }

    subject = f"Business Cards Processed - {len(processed_cards)} card(s)"

    body_lines = [f"Processed {len(processed_cards)} business card(s):\n"]

    for item in processed_cards:
        card = item["card_data"]
        match = item["account_match"]
        action = item["action"]

        body_lines.append(
            f"{action_emoji[action.action]} {status_emoji[match.status]} "
            f"{card.name} - {card.company}"
        )
        body_lines.append(f"   Email: {card.email}")
        body_lines.append(f"   Phone: {card.phone}")
        body_lines.append(f"   Title: {card.title}")
        body_lines.append(
            f"   Account: {match.account_name or 'Not in account list'} "
            f"({match.confidence:.0%} match)"
        )
        body_lines.append(f"   Action: {action.action.upper()}")
        body_lines.append("")

    body_lines.append("\nLegend:")
    body_lines.append("✅ Auto-linked to account (≥80% confidence)")
    body_lines.append("⚠️ Needs manual review (60-79% confidence)")
    body_lines.append("❓ Company not in account list")
    body_lines.append("➕ New contact created")
    body_lines.append("🔄 Contact updated (person switched companies)")
    body_lines.append("⏭️ Duplicate card skipped")

    body = "\n".join(body_lines)

    send_email(user_email, subject, body)
    print(f"  → Sent confirmation email to {user_email}")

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

The system will keep improving!
    """
    send_email(user_email, subject, body)

# Main entry point
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == '--authenticate':
        print("Running Authentication Flow...")
        print("IMPORTANT: This will request access to Gmail AND Google Contacts")
        run_authentication_flow()
    else:
        # Check required environment variables
        required_vars = ["ANTHROPIC_API_KEY", "GOOGLE_AI_API_KEY"]
        for var in required_vars:
            if not os.getenv(var):
                print(f"WARNING: Environment variable '{var}' not set.")

        try:
            # CRITICAL: Windows requires WindowsSelectorEventLoopPolicy
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
            asyncio.run(email_monitoring_loop())
        except KeyboardInterrupt:
            print("\nShutting down Business Card Reader system.")
```

### Integration Points

```yaml
GOOGLE_APIS.PY:
  - ADD scope: "https://www.googleapis.com/auth/contacts" to CONFIG["scopes"]
  - CREATE function: get_contacts_service() mirroring get_gmail_service()
  - PRESERVE: All existing Gmail, Sheets, Drive functions

AUTHENTICATION:
  - User MUST re-run: python src/main.py --authenticate
  - Why: Existing gmail_token.json doesn't have contacts scope
  - Browser will open to request new permissions

EMAIL MONITORING:
  - Reuse: check_new_emails(), extract_email_attachments(), mark_email_read()
  - Query: "is:unread has:attachment" to find emails with images
  - Pattern: Same asyncio loop from expense automation

ACCOUNTS CSV:
  - Load ONCE at startup with pandas
  - Cache in memory (DataFrame)
  - NEVER write to CSV - read-only
  - Columns used: Account Name, Address, City, State, Zip
```

## Validation Loop

### Level 1: Syntax & Style

```bash
# No linting/type checking specified in requirements
# Focus on functional testing with real data
```

### Level 2: Unit Tests (Using Real Business Cards)

```python
# test_card_processor.py - Maximum 3 tests per CLAUDE.md rules
def test_extract_ed_remsen_card():
    """Test LLM extraction with Ed Remsen card (C&L Plumbing)."""
    with open("examples/20251008_154815.jpg", "rb") as f:
        image_bytes = f.read()

    card_data = extract_card_data(image_bytes)

    assert card_data is not None
    assert "Ed Remsen" in card_data.name or "Remsen" in card_data.name
    assert "C&L Plumbing" in card_data.company or "CandL" in card_data.company
    print(f"✓ Extracted: {card_data.name} from {card_data.company}")

def test_match_cl_plumbing_account():
    """Test fuzzy matching - Ed Remsen card should match CLP001."""
    accounts_df = load_accounts_csv()

    # Card says "C&L Plumbing Supply Inc."
    # CSV says "C & L PLUMBING SUPPLY, INC."
    account_match = match_account(
        "C&L Plumbing Supply Inc.",
        "196 Merrick Road, Lynbrook, NY 11563",
        accounts_df
    )

    assert account_match.account_name == "C & L PLUMBING SUPPLY, INC."
    assert account_match.confidence >= 0.80
    assert account_match.status == "auto_linked"
    print(f"✓ Matched with {account_match.confidence:.0%} confidence")

def test_musical_chairs_person_switches_companies():
    """Test Musical Chairs - same person, different company = UPDATE."""
    # Create initial contact
    card1 = CardData(
        name="John Smith",
        title="Sales",
        company="ABC Tile",
        address="123 Main St",
        phone="555-1234",
        email="john@abc.com",
        linkedin=None,
        confidence=0.95
    )

    service = get_contacts_service()
    match1 = AccountMatch("ABC Tile", 0.85, "auto_linked", "company_and_address")
    action1 = handle_contact(card1, match1, service)

    assert action1.action == "created"

    # Same person, new company
    card2 = CardData(
        name="John Smith",
        title="Manager",
        company="XYZ Supply",
        address="456 Oak Ave",
        phone="555-5678",
        email="john@xyz.com",
        linkedin=None,
        confidence=0.95
    )

    match2 = AccountMatch("XYZ Supply", 0.90, "auto_linked", "company_and_address")
    action2 = handle_contact(card2, match2, service)

    assert action2.action == "updated"  # Not "created"
    print("✓ Musical Chairs working - person job change detected")
```

### Level 3: Integration Test

```bash
# Manual testing workflow:

# 1. Re-authenticate with contacts scope
python src/main.py --authenticate

# 2. Start monitoring
python src/main.py

# 3. Email the 4 sample business cards to waterstoneexpenses@gmail.com
# Expected results:
# - Israel Tepper (Kurrent): Created, Unlinked (not in CSV)
# - Lisanne Briggs (Green Art): Created, check if in CSV
# - Ed Remsen (C&L Plumbing): Created, Auto-linked to CLP001 (≥80% match)
# - Kate Dellon (Dellon Sales): Created, check if in CSV

# 4. Check confirmation email
# Should list all 4 cards with status emoji

# 5. Verify in Google Contacts
# - Go to contacts.google.com
# - Search for "Ed Remsen"
# - Check custom fields: Account = "C & L PLUMBING SUPPLY, INC.", AccountStatus = "auto_linked"

# 6. Test duplicate detection
# Email Ed Remsen card AGAIN
# Expected: action = "skipped" (same person, same company)

# 7. Test Musical Chairs
# Create a fake card: "Ed Remsen" at "ABC Tile Company"
# Expected: action = "updated" (same person, different company)
```

## Final Validation Checklist

- [ ] All tests pass with real business card images
- [ ] Ed Remsen card matches CLP001 account with ≥80% confidence
- [ ] Contacts created in Google Contacts with custom fields
- [ ] Manual test: Email 4 cards, verify confirmation email
- [ ] Manual test: Duplicate card is skipped
- [ ] Manual test: Person switching companies updates contact (not duplicate)
- [ ] Error cases handled: blurry image, no match, ambiguous match
- [ ] Email confirmations include all required information
- [ ] System runs continuously without crashing
- [ ] Accounts CSV never modified (read-only)

---

## Anti-Patterns to Avoid

- ❌ Don't create new Gmail monitoring patterns - reuse from expense automation
- ❌ Don't modify accounts CSV - it's read-only
- ❌ Don't create test folders or mock data - use real business cards only
- ❌ Don't use pytesseract or other OCR - LLM vision only
- ❌ Don't create duplicate contacts - Musical Chairs logic prevents this
- ❌ Don't skip address verification - two-factor matching is critical
- ❌ Don't use connections.list for searching - use searchContacts API
- ❌ Don't forget to re-authenticate after adding contacts scope

---

## PRP Quality Score

**Confidence Level: 9/10**

**Rationale:**
- ✅ All necessary context included (API docs, code patterns, gotchas)
- ✅ Validation gates are executable with real business cards
- ✅ References existing patterns from expense automation
- ✅ Clear implementation path with 7 sequential tasks
- ✅ Error handling documented (fallback providers, email errors)
- ✅ Musical Chairs logic clearly explained with pseudocode
- ✅ Fuzzy matching algorithm detailed with scoring weights
- ✅ Real examples from CSV for testing (Ed Remsen → CLP001)
- ⚠️ Minor risk: Google People API quirks (warmup, etag handling)
- ⚠️ Minor risk: Fuzzy matching threshold tuning may need adjustment

**Deductions:**
- -1 for potential Google People API implementation quirks that may require debugging

**One-pass implementation success probability: Very High (90%)**

The PRP provides comprehensive context, detailed pseudocode, real test cases, and mirrors proven patterns from the expense automation system. The main risks are API-specific quirks that can be debugged iteratively.
