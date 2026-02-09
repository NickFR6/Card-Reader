# src/audit_mailchimp_tags.py

"""Audit Mailchimp tags to see which are actually in use."""

import os
from dotenv import load_dotenv
load_dotenv()

from google_apis import get_contacts_service
from mailchimp_sync import get_current_tags

def audit_mailchimp_tags():
    """
    Check which Mailchimp tags are actually in use across all contacts.
    """
    print("="*60)
    print("MAILCHIMP TAG AUDIT")
    print("="*60)
    print()

    contacts_service = get_contacts_service()
    api_key = os.getenv("MAILCHIMP_API_KEY")
    list_id = os.getenv("MAILCHIMP_LIST_ID")

    if not api_key or not list_id:
        print("ERROR: Mailchimp not configured")
        return

    # Get all contacts
    print("Fetching all contacts...")
    results = contacts_service.people().connections().list(
        resourceName='people/me',
        pageSize=1000,
        personFields='names,emailAddresses'
    ).execute()

    connections = results.get('connections', [])
    print(f"Found {len(connections)} contacts\n")

    # Count tag usage across all contacts
    tag_usage = {}
    checked = 0

    print("Checking tags on all contacts...\n")

    for contact in connections:
        emails = contact.get('emailAddresses', [])
        if not emails:
            continue

        email = emails[0].get('value', '')
        if not email:
            continue

        checked += 1

        # Get tags for this contact
        tags = get_current_tags(api_key, list_id, email)

        for tag in tags:
            tag_usage[tag] = tag_usage.get(tag, 0) + 1

        if checked % 50 == 0:
            print(f"  Checked {checked} contacts...")

    print(f"\nChecked {checked} contacts with email addresses\n")
    print("="*60)
    print("TAG USAGE REPORT")
    print("="*60)
    print()

    if not tag_usage:
        print("No tags found on any contacts!")
        return

    # Sort by usage count
    sorted_tags = sorted(tag_usage.items(), key=lambda x: x[1], reverse=True)

    print(f"ACTIVE TAGS ({len(sorted_tags)} tags in use):\n")

    for tag, count in sorted_tags:
        print(f"  {tag:40s} → {count:3d} contacts")

    print()
    print("="*60)
    print(f"SUMMARY:")
    print(f"  Total unique tags in use: {len(sorted_tags)}")
    print(f"  Total contacts checked: {checked}")
    print("="*60)
    print()
    print("NOTE: Mailchimp may show MORE tags in the audience settings")
    print("because it keeps ALL tags that have EVER been used, even if")
    print("they're no longer active on any contacts.")
    print()

if __name__ == "__main__":
    audit_mailchimp_tags()
