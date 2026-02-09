# src/import_csv_contacts.py

"""Import contacts from CSV file (email + name only)."""

import pandas as pd
from dotenv import load_dotenv
load_dotenv()

from google_apis import get_contacts_service
from contact_manager import get_or_create_group, add_contact_to_groups, simplify_company_name
from mailchimp_sync import sync_contact_to_mailchimp
from card_processor import CardData

def build_domain_to_company_map(service):
    """
    Build mapping of email domains to company names from existing contacts.

    Returns dict like: {"ferguson.com": "Ferguson Bath, Kitchen & Lighting Gallery"}
    """
    print("Building domain-to-company map from existing contacts...")

    domain_map = {}

    try:
        # Get all contacts with email and company info
        results = service.people().connections().list(
            resourceName='people/me',
            pageSize=1000,
            personFields='emailAddresses,organizations'
        ).execute()

        connections = results.get('connections', [])

        for contact in connections:
            # Get email domain
            emails = contact.get('emailAddresses', [])
            if not emails:
                continue

            email = emails[0].get('value', '')
            if '@' not in email:
                continue

            domain = email.split('@')[1].lower()

            # Get company name
            orgs = contact.get('organizations', [])
            if not orgs:
                continue

            company = orgs[0].get('name', '')
            if not company:
                continue

            # Add to map (first occurrence wins)
            if domain not in domain_map:
                domain_map[domain] = company

        print(f"  Found {len(domain_map)} unique company domains")

        # Show some examples
        if domain_map:
            print("  Examples:")
            for domain, company in list(domain_map.items())[:5]:
                print(f"    {domain} → {company}")

        return domain_map

    except Exception as e:
        print(f"  Error building domain map: {e}")
        return {}

def search_contact_by_email(email: str, service):
    """Search Google Contacts by email address."""
    try:
        results = service.people().searchContacts(
            query=email,
            readMask="names,emailAddresses"
        ).execute()

        contacts = results.get("results", [])
        if contacts:
            return contacts[0].get("person")
        return None

    except Exception as e:
        print(f"  Error searching for {email}: {e}")
        return None

def import_csv_contacts(csv_path: str, tag_name: str = "Email List Import"):
    """
    Import contacts from CSV with columns: Email (A), Name (B).

    Args:
        csv_path: Path to CSV file
        tag_name: Label/tag to apply to imported contacts
    """
    print(f"Importing contacts from: {csv_path}")
    print(f"Tag: {tag_name}\n")

    # Read CSV
    try:
        df = pd.read_csv(csv_path, header=None, names=["email", "name"])
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return

    # Get Google Contacts service
    contacts_service = get_contacts_service()

    # Build domain-to-company map from existing contacts
    domain_map = build_domain_to_company_map(contacts_service)
    print()

    # Get or create import group
    group_id = get_or_create_group(tag_name, contacts_service)

    stats = {
        "created": 0,
        "skipped": 0,
        "errors": 0,
        "matched_companies": 0
    }

    for idx, row in df.iterrows():
        email = str(row["email"]).strip() if pd.notna(row["email"]) else ""
        name = str(row["name"]).strip() if pd.notna(row["name"]) else ""

        if not email or "@" not in email:
            print(f"Row {idx+1}: Skipping invalid email")
            stats["errors"] += 1
            continue

        print(f"Row {idx+1}: {email} ({name or 'No name'})")

        # Check if contact already exists
        existing = search_contact_by_email(email, contacts_service)

        if existing:
            print(f"  -> Already exists, skipping")
            stats["skipped"] += 1
            continue

        # Parse name
        if name:
            name_parts = name.split(maxsplit=1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ""
        else:
            first_name = email.split("@")[0]  # Use email prefix as name
            last_name = ""

        # Check if domain matches a known company
        domain = email.split('@')[1].lower()
        matched_company = domain_map.get(domain)

        # Create contact
        try:
            contact = {
                "names": [{
                    "givenName": first_name,
                    "familyName": last_name
                }],
                "emailAddresses": [{"value": email}]
            }

            # Add company if matched
            if matched_company:
                contact["organizations"] = [{"name": matched_company}]

            result = contacts_service.people().createContact(body=contact).execute()
            contact_id = result["resourceName"]

            # Build tags list (use simplified company name)
            tags = [tag_name]
            simplified_company = None
            if matched_company:
                simplified_company = simplify_company_name(matched_company)
                tags.append(simplified_company)
                print(f"  -> Matched company: {simplified_company}")
                stats["matched_companies"] += 1

            # Add to import group
            if group_id:
                contacts_service.contactGroups().members().modify(
                    resourceName=group_id,
                    body={"resourceNamesToAdd": [contact_id]}
                ).execute()

            # Add to company group if matched
            if matched_company:
                add_contact_to_groups(contact_id, matched_company, None, contacts_service)

            # Sync to Mailchimp with tags
            card_data = CardData(
                name=f"{first_name} {last_name}".strip(),
                title=None,
                company=simplified_company if matched_company else "",
                address=None,
                phone=None,
                email=email,
                linkedin=None,
                confidence=1.0
            )
            sync_contact_to_mailchimp(card_data, tags)

            print(f"  -> Created contact")
            stats["created"] += 1

        except Exception as e:
            print(f"  -> Error creating contact: {e}")
            stats["errors"] += 1

    print(f"\n{'='*50}")
    print(f"Import Complete!")
    print(f"  Created: {stats['created']}")
    print(f"  Matched to companies: {stats['matched_companies']}")
    print(f"  Skipped (duplicates): {stats['skipped']}")
    print(f"  Errors: {stats['errors']}")
    print(f"{'='*50}")

if __name__ == "__main__":
    csv_path = r"C:\temp\sent_addresses_cleaned.csv"
    import_csv_contacts(csv_path, tag_name="Email List Import")
