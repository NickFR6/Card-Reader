# src/retag_all_contacts.py

"""Retag all existing contacts with simplified tag system."""

import os
from dotenv import load_dotenv
load_dotenv()

from google_apis import get_contacts_service
from contact_manager import extract_role_tags, simplify_company_name
from mailchimp_sync import replace_tags
from card_processor import CardData

def retag_all_contacts():
    """
    Retag all existing contacts with simplified company and role tags.

    This updates:
    - Mailchimp tags to use simplified versions
    - Does NOT change Google Contacts (those labels can stay as-is)
    """
    print("Starting retag operation...")
    print("This will update Mailchimp tags for all contacts with simplified versions.")
    print()

    # Get Google Contacts service
    contacts_service = get_contacts_service()

    stats = {
        "total": 0,
        "retagged": 0,
        "skipped": 0,
        "errors": 0
    }

    try:
        # Get all contacts
        print("Fetching all contacts...")
        results = contacts_service.people().connections().list(
            resourceName='people/me',
            pageSize=1000,
            personFields='names,emailAddresses,organizations'
        ).execute()

        connections = results.get('connections', [])
        stats["total"] = len(connections)

        print(f"Found {stats['total']} contacts\n")

        for idx, contact in enumerate(connections, 1):
            # Get contact info
            names = contact.get('names', [])
            emails = contact.get('emailAddresses', [])
            orgs = contact.get('organizations', [])

            if not names or not emails:
                stats["skipped"] += 1
                continue

            name = names[0].get('displayName', '')
            email = emails[0].get('value', '')

            # Get company and title
            company = ""
            title = ""
            if orgs:
                company = orgs[0].get('name', '')
                title = orgs[0].get('title', '')

            if not email:
                stats["skipped"] += 1
                continue

            print(f"[{idx}/{stats['total']}] {name} ({email})")

            # Build simplified tags
            tags = []
            simplified_company = None

            # Add simplified company tag
            if company:
                simplified_company = simplify_company_name(company)
                tags.append(simplified_company)
                print(f"  Company: {company} → {simplified_company}")

            # Add role tags
            if title:
                role_tags = extract_role_tags(title)
                tags.extend(role_tags)
                if role_tags:
                    print(f"  Roles: {', '.join(role_tags)}")

            if not tags:
                print(f"  -> No tags, skipping")
                stats["skipped"] += 1
                continue

            # Replace Mailchimp tags (remove old, add new)
            try:
                api_key = os.getenv("MAILCHIMP_API_KEY")
                list_id = os.getenv("MAILCHIMP_LIST_ID")

                if not api_key or not list_id:
                    print(f"  -> Mailchimp not configured, skipping")
                    stats["errors"] += 1
                    continue

                # This will remove ALL old tags and add only the new simplified ones
                success = replace_tags(api_key, list_id, email, tags)

                if success:
                    print(f"  -> Replaced tags with: {', '.join(tags)}")
                    stats["retagged"] += 1
                else:
                    print(f"  -> Failed to replace tags")
                    stats["errors"] += 1

            except Exception as e:
                print(f"  -> Error: {e}")
                stats["errors"] += 1

        print(f"\n{'='*60}")
        print(f"Retag Complete!")
        print(f"  Total contacts: {stats['total']}")
        print(f"  Retagged: {stats['retagged']}")
        print(f"  Skipped (no email/tags): {stats['skipped']}")
        print(f"  Errors: {stats['errors']}")
        print(f"{'='*60}")

    except Exception as e:
        print(f"FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("="*60)
    print("RETAG ALL CONTACTS WITH SIMPLIFIED TAGS")
    print("="*60)
    print()

    response = input("This will update Mailchimp tags for ALL contacts. Continue? (yes/no): ")

    if response.lower() in ['yes', 'y']:
        retag_all_contacts()
    else:
        print("Cancelled.")
