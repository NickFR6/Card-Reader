# Business Card Reader System

Automatically process emailed business card photos, extract contact information using LLM vision, match contacts to accounts, and manage Google Contacts with intelligent handling of job-hopping.

## Features

- **LLM Vision Extraction**: Uses Claude (primary) and Gemini (fallback) to extract business card data
- **Two-Factor Account Matching**: Matches contacts to accounts using company name (70%) + address (30%) with fuzzy string matching
- **Musical Chairs Logic**: Updates contacts when people switch companies instead of creating duplicates
- **Google Contacts Integration**: Stores contacts with custom fields (Account, AccountStatus, DateAdded, CardSource)
- **Email Confirmations**: Sends status updates for each processed card
- **Real-Time Processing**: Monitors waterstoneexpenses@gmail.com every 60 seconds

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Verify Configuration Files

Ensure these files exist:
- `.env` - API keys (ANTHROPIC_API_KEY, GOOGLE_AI_API_KEY)
- `gmail_credentials.json` - OAuth credentials
- `config/service-account.json` - Google service account
- `examples/WATERSTONE ACCOUNTS 2025- WATERSTONE 2025 ACCOUNT LIST 8.27.25.csv` - Accounts list

### 3. Authenticate with Google

**IMPORTANT**: You must run authentication FIRST to get the contacts scope:

```bash
python src/main.py --authenticate
```

This will:
1. Open your browser
2. Ask you to grant access to Gmail AND Google Contacts
3. Create `gmail_token.json` with the necessary permissions

### 4. Run the System

```bash
python src/main.py
```

The system will:
- Monitor waterstoneexpenses@gmail.com for emails with image attachments
- Process business card images automatically
- Match contacts to accounts from the CSV
- Create/update Google Contacts
- Send confirmation emails

## Usage

1. **Email business cards** to waterstoneexpenses@gmail.com
2. **Attach images** (JPG, PNG, or PDF)
3. **Wait for confirmation** email with processing results

## How It Works

### 1. LLM Vision Extraction
- Primary: Anthropic Claude (claude-sonnet-4-20250514)
- Fallback: Google Gemini (gemini-1.5-pro-latest)
- Extracts: Name, Title, Company, Address, Phone, Email, LinkedIn

### 2. Account Matching
- Loads accounts CSV (read-only)
- Fuzzy matches company name using token_sort_ratio
- Verifies address proximity (city, state, ZIP)
- Combined confidence score:
  - ≥80% = Auto-linked
  - 60-79% = Needs review
  - <60% = Unlinked

### 3. Musical Chairs Contact Management
- Searches Google Contacts by name
- **Same person, same company** → Skip (duplicate)
- **Same person, different company** → Update (they moved)
- **New person** → Create contact

### 4. Email Confirmation
- Status emoji: ✅ Auto-linked, ⚠️ Needs review, ❓ Unlinked
- Action emoji: ➕ Created, 🔄 Updated, ⏭️ Skipped
- Lists all processed cards with details

## File Structure

```
C:\CARD Reader\
├── src/
│   ├── google_apis.py          # Gmail, Sheets, Drive, Contacts services
│   ├── card_processor.py       # LLM vision extraction
│   ├── account_matcher.py      # Fuzzy string matching
│   ├── contact_manager.py      # Google Contacts CRUD + Musical Chairs
│   └── main.py                 # Email monitoring orchestration
├── examples/
│   ├── *.jpg                   # Sample business cards
│   └── *.csv                   # Accounts list (read-only)
├── config/
│   └── service-account.json    # Google service account
├── .env                        # API keys
├── gmail_credentials.json      # OAuth credentials
├── gmail_token.json            # OAuth token (created by --authenticate)
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Example: Ed Remsen Card

**Card Text**:
- Name: Ed Remsen
- Title: Sales / Design Manager
- Company: C&L Plumbing Supply Inc.
- Address: 196 Merrick Road, Lynbrook, NY 11563
- Phone: (516) 599-6655
- Email: ed@candlplumbingsupply.com

**Expected Result**:
- ✅ Auto-linked to account: "C & L PLUMBING SUPPLY, INC." (CLP001)
- Confidence: 90%+ (exact address match)
- Action: Created (new contact)

## Testing

To test with the sample business cards:

1. Email the 4 sample images to waterstoneexpenses@gmail.com
2. Check confirmation email for processing results
3. Verify contacts in Google Contacts at contacts.google.com
4. Check custom fields: Account, AccountStatus, DateAdded

Expected results:
- Israel Tepper (Kurrent): ❓ Unlinked (not in CSV)
- Ed Remsen (C&L Plumbing): ✅ Auto-linked (CLP001)
- Others: Check against CSV

## Troubleshooting

### Authentication Issues
- Delete `gmail_token.json` and re-run `python src/main.py --authenticate`
- Ensure you granted access to both Gmail AND Contacts

### Card Extraction Fails
- Check that ANTHROPIC_API_KEY and GOOGLE_AI_API_KEY are set in .env
- Ensure image is clear, well-lit, and in focus
- Try rotating the image if text is sideways

### Account Not Matching
- Check that company name appears in accounts CSV
- Verify address includes city and state
- Confidence threshold is 80% for auto-linking

### Contact Not Created
- Check Google Contacts permissions in gmail_token.json
- Look for error messages in terminal output
- Verify contacts service is working: contacts.google.com

## Important Notes

- **Accounts CSV is READ-ONLY**: The system never modifies the accounts list
- **Windows Compatibility**: Uses WindowsSelectorEventLoopPolicy for asyncio
- **No Duplicate Contacts**: Musical Chairs logic prevents duplicates per person
- **Syncs to Phone**: Google Contacts automatically syncs to Android/iOS

## Stop the System

Press `Ctrl+C` to gracefully shut down the monitoring loop.
