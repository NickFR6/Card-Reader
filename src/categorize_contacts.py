# src/categorize_contacts.py

"""Categorize all contacts into simple groups for easy email campaigns."""

import os
from dotenv import load_dotenv
load_dotenv()

from google_apis import get_contacts_service
from contact_manager import simplify_company_name, extract_role_tags
from mailchimp_sync import replace_tags

def determine_category(email: str, company: str, title: str) -> str:
    """
    Determine simple category for contact.

    Categories:
    - "Waterstone Team" - Internal coworkers
    - "A&D" - Architects & Interior Designers
    - "Vendor/Showroom" - All suppliers, showrooms, sales contacts
    """
    email_lower = email.lower() if email else ""
    title_lower = title.lower() if title else ""

    # Internal team (Waterstone email addresses)
    if "@waterstoneco.com" in email_lower or "@waterstone" in email_lower:
        return "Waterstone Team"

    # Architects & Designers
    if any(word in title_lower for word in ["architect", "designer", "design"]):
        return "A&D"

    # Everything else is Vendor/Showroom (Ferguson, Frank Webb, suppliers, etc.)
    return "Vendor/Showroom"

def categorize_all_contacts():
    """
    Clean up ALL tags and replace with ONE simple category per contact.
    """
    print("="*60)
    print("SIMPLE CONTACT CATEGORIZATION")
    print("="*60)
    print()
    print("This will REMOVE all messy tags and replace with clean ones:")
    print("  • Category: Vendor/Showroom, A&D, or Waterstone Team")
    print("  • Company: Ferguson, Frank Webb, etc. (simplified)")
    print("  • Role: Sales, Management, Customer Service, etc.")
    print()
    print("Max 3-4 tags per contact (well under 10 limit)")
    print()

    # Get services
    contacts_service = get_contacts_service()
    api_key = os.getenv("MAILCHIMP_API_KEY")
    list_id = os.getenv("MAILCHIMP_LIST_ID")

    if not api_key or not list_id:
        print("ERROR: Mailchimp not configured")
        return

    stats = {
        "total": 0,
        "vendor": 0,
        "ad": 0,
        "internal": 0,
        "errors": 0
    }

    try:
        # Get all contacts
        print("Fetching contacts...")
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
                continue

            name = names[0].get('displayName', '')
            email = emails[0].get('value', '')

            company = ""
            title = ""
            if orgs:
                company = orgs[0].get('name', '')
                title = orgs[0].get('title', '')

            if not email:
                continue

            # Build clean tag list
            tags = []

            # 1. Category tag
            category = determine_category(email, company, title)
            tags.append(category)

            # 2. Simplified company tag
            if company:
                simplified_company = simplify_company_name(company)
                tags.append(simplified_company)

            # 3. Role tags (simplified)
            if title:
                role_tags = extract_role_tags(title)
                tags.extend(role_tags)

            print(f"[{idx}/{stats['total']}] {name}")
            print(f"  Email: {email}")
            if company:
                print(f"  Company: {company} → {simplify_company_name(company)}")
            if title:
                print(f"  Title: {title}")

            # Show current tags before replacement
            from mailchimp_sync import get_current_tags
            current_tags = get_current_tags(api_key, list_id, email)
            if current_tags:
                print(f"  Old tags: {', '.join(current_tags[:5])}{'...' if len(current_tags) > 5 else ''}")
            print(f"  → New tags: {', '.join(tags)}")

            # Track stats
            if category == "Vendor/Showroom":
                stats["vendor"] += 1
            elif category == "A&D":
                stats["ad"] += 1
            elif category == "Waterstone Team":
                stats["internal"] += 1

            # Replace ALL old tags with clean new ones
            try:
                success = replace_tags(api_key, list_id, email, tags)
                if not success:
                    print(f"  → Error updating tags")
                    stats["errors"] += 1
            except Exception as e:
                print(f"  → Error: {e}")
                stats["errors"] += 1

        print(f"\n{'='*60}")
        print(f"Categorization Complete!")
        print(f"  Total: {stats['total']}")
        print(f"  Vendor/Showroom: {stats['vendor']}")
        print(f"  A&D: {stats['ad']}")
        print(f"  Waterstone Team: {stats['internal']}")
        print(f"  Errors: {stats['errors']}")
        print(f"{'='*60}")
        print()
        print("MAILCHIMP CAMPAIGN EXAMPLES:")
        print()
        print("  Email ALL vendors/showrooms:")
        print("    → Select tag: 'Vendor/Showroom'")
        print()
        print("  Email ONLY Ferguson contacts:")
        print("    → Select tags: 'Vendor/Showroom' AND 'Ferguson'")
        print()
        print("  Email all showroom managers:")
        print("    → Select tags: 'Vendor/Showroom' AND 'Management'")
        print()
        print("  Email Ferguson sales people:")
        print("    → Select tags: 'Ferguson' AND 'Sales'")
        print()
        print("  Email all A&D (architects/designers):")
        print("    → Select tag: 'A&D'")
        print()
        print("  Avoid emailing coworkers:")
        print("    → Exclude tag: 'Waterstone Team'")
        print()

    except Exception as e:
        print(f"FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    response = input("Continue? (yes/no): ")

    if response.lower() in ['yes', 'y']:
        categorize_all_contacts()
    else:
        print("Cancelled.")
