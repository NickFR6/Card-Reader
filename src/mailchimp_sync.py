# src/mailchimp_sync.py

"""Mailchimp integration for syncing business card contacts."""

import os
import requests
import hashlib
from typing import Optional, List

def get_datacenter(api_key: str) -> str:
    """Extract datacenter from API key (e.g., us11)."""
    return api_key.split("-")[-1]

def get_subscriber_hash(email: str) -> str:
    """Generate MD5 hash of lowercase email for Mailchimp subscriber ID."""
    return hashlib.md5(email.lower().encode()).hexdigest()

def get_list_id(api_key: str, list_name: str) -> Optional[str]:
    """
    Get Mailchimp list ID by audience name.

    Returns list_id or None if not found.
    """
    dc = get_datacenter(api_key)
    url = f"https://{dc}.api.mailchimp.com/3.0/lists"

    try:
        response = requests.get(
            url,
            auth=("apikey", api_key),
            timeout=10
        )
        response.raise_for_status()

        lists = response.json().get("lists", [])
        for lst in lists:
            if lst["name"].lower() == list_name.lower():
                return lst["id"]

        return None

    except Exception as e:
        print(f"  Mailchimp: Error fetching lists: {e}")
        return None

def add_or_update_contact(
    api_key: str,
    list_id: str,
    email: str,
    first_name: str,
    last_name: str,
    phone: Optional[str] = None,
    company: Optional[str] = None,
    tags: Optional[List[str]] = None
) -> bool:
    """
    Add or update contact in Mailchimp.

    Uses PUT request to add new or update existing contact.
    Returns True if successful, False otherwise.
    """
    if not email:
        return False

    dc = get_datacenter(api_key)
    subscriber_hash = get_subscriber_hash(email)
    url = f"https://{dc}.api.mailchimp.com/3.0/lists/{list_id}/members/{subscriber_hash}"

    # Prepare contact data
    data = {
        "email_address": email,
        "status_if_new": "subscribed",  # Auto-subscribe new contacts
        "merge_fields": {
            "FNAME": first_name or "",
            "LNAME": last_name or ""
        }
    }

    # Add phone if provided
    if phone:
        data["merge_fields"]["PHONE"] = phone

    # Add company if provided
    if company:
        data["merge_fields"]["COMPANY"] = company

    try:
        # PUT request creates or updates
        response = requests.put(
            url,
            auth=("apikey", api_key),
            json=data,
            timeout=10
        )
        response.raise_for_status()

        # Add tags if provided
        if tags:
            add_tags(api_key, list_id, email, tags)

        return True

    except Exception as e:
        print(f"  Mailchimp: Error adding contact {email}: {e}")
        return False

def add_tags(
    api_key: str,
    list_id: str,
    email: str,
    tags: List[str]
) -> bool:
    """
    Add tags to a Mailchimp contact.

    Tags are case-insensitive and spaces are allowed.
    """
    if not tags:
        return True

    dc = get_datacenter(api_key)
    subscriber_hash = get_subscriber_hash(email)
    url = f"https://{dc}.api.mailchimp.com/3.0/lists/{list_id}/members/{subscriber_hash}/tags"

    # Format tags for Mailchimp
    tag_data = {
        "tags": [{"name": tag, "status": "active"} for tag in tags]
    }

    try:
        response = requests.post(
            url,
            auth=("apikey", api_key),
            json=tag_data,
            timeout=10
        )
        response.raise_for_status()
        return True

    except Exception as e:
        print(f"  Mailchimp: Error adding tags to {email}: {e}")
        return False

def get_current_tags(
    api_key: str,
    list_id: str,
    email: str
) -> List[str]:
    """Get current tags for a Mailchimp contact."""
    dc = get_datacenter(api_key)
    subscriber_hash = get_subscriber_hash(email)
    url = f"https://{dc}.api.mailchimp.com/3.0/lists/{list_id}/members/{subscriber_hash}/tags"

    try:
        response = requests.get(
            url,
            auth=("apikey", api_key),
            timeout=10
        )
        response.raise_for_status()

        tags_data = response.json().get("tags", [])
        return [tag["name"] for tag in tags_data]

    except Exception as e:
        print(f"  Mailchimp: Error getting tags for {email}: {e}")
        return []

def replace_tags(
    api_key: str,
    list_id: str,
    email: str,
    new_tags: List[str]
) -> bool:
    """
    Replace all tags for a contact (remove old, add new).

    This removes ALL existing tags and adds only the new ones.
    """
    if not email:
        return False

    dc = get_datacenter(api_key)
    subscriber_hash = get_subscriber_hash(email)
    url = f"https://{dc}.api.mailchimp.com/3.0/lists/{list_id}/members/{subscriber_hash}/tags"

    # Get current tags
    current_tags = get_current_tags(api_key, list_id, email)

    print(f"    DEBUG: Found {len(current_tags)} current tags to remove")

    # Build tag operations: deactivate all old, activate new
    tag_operations = []

    # Deactivate all current tags
    for tag in current_tags:
        tag_operations.append({"name": tag, "status": "inactive"})

    # Activate new tags
    for tag in new_tags:
        tag_operations.append({"name": tag, "status": "active"})

    if not tag_operations:
        return True

    tag_data = {"tags": tag_operations}

    print(f"    DEBUG: Sending {len(tag_operations)} tag operations ({len(current_tags)} deactivate, {len(new_tags)} activate)")

    try:
        response = requests.post(
            url,
            auth=("apikey", api_key),
            json=tag_data,
            timeout=10
        )
        response.raise_for_status()

        print(f"    DEBUG: Tags replaced successfully (HTTP {response.status_code})")
        return True

    except Exception as e:
        print(f"  Mailchimp: Error replacing tags for {email}: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"    Response: {e.response.text}")
        return False

def sync_contact_to_mailchimp(
    card_data,
    tags: List[str],
    api_key: Optional[str] = None,
    list_id: Optional[str] = None
) -> bool:
    """
    Sync business card contact to Mailchimp with tags.

    Args:
        card_data: CardData object with contact info
        tags: List of tags (company, role tags)
        api_key: Mailchimp API key (from env if not provided)
        list_id: Mailchimp list ID (from env if not provided)

    Returns:
        True if successful, False otherwise
    """
    if not api_key:
        api_key = os.getenv("MAILCHIMP_API_KEY")

    if not list_id:
        list_id = os.getenv("MAILCHIMP_LIST_ID")

    if not api_key or not list_id:
        print("  Mailchimp: API key or List ID not configured")
        return False

    if not card_data.email:
        print("  Mailchimp: No email address, skipping")
        return False

    # Split name
    name_parts = card_data.name.split(maxsplit=1)
    first_name = name_parts[0]
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    # Add contact
    success = add_or_update_contact(
        api_key=api_key,
        list_id=list_id,
        email=card_data.email,
        first_name=first_name,
        last_name=last_name,
        phone=card_data.phone,
        company=card_data.company,
        tags=tags
    )

    if success:
        tag_str = ", ".join(tags) if tags else "none"
        print(f"  Mailchimp: Synced {card_data.email} (tags: {tag_str})")

    return success
