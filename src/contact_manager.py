# src/contact_manager.py

"""Google Contacts management with Musical Chairs logic for job-hopping."""

from typing import Optional, Dict, List
from dataclasses import dataclass
from datetime import datetime
import re

from card_processor import CardData
from account_matcher import AccountMatch
from mailchimp_sync import sync_contact_to_mailchimp

_group_cache = {}

@dataclass
class ContactAction:
    action: str
    contact_id: str
    person_name: str

@dataclass
class Correction:
    name: str
    correct_company: Optional[str] = None
    correct_email: Optional[str] = None

def handle_contact(card_data: CardData, account_match: AccountMatch, contacts_service) -> ContactAction:
    existing = search_contact_by_name(card_data.name, contacts_service)
    if not existing:
        contact_id = create_contact(card_data, account_match, contacts_service)
        return ContactAction(action="created", contact_id=contact_id, person_name=card_data.name)
    existing_orgs = existing.get("organizations", [])
    existing_company = existing_orgs[0].get("name", "") if existing_orgs else ""
    if existing_company.lower() == card_data.company.lower():
        category = categorize_contact(card_data.email, card_data.company, card_data.title)
        tags = [category]
        add_contact_to_groups(existing["resourceName"], card_data.company, card_data.title, contacts_service)
        sync_contact_to_mailchimp(card_data, tags)
        return ContactAction(action="skipped", contact_id=existing["resourceName"], person_name=card_data.name)
    update_contact(existing["resourceName"], card_data, account_match, contacts_service)
    return ContactAction(action="updated", contact_id=existing["resourceName"], person_name=card_data.name)

def search_contact_by_name(name: str, service) -> Optional[Dict]:
    try:
        results = service.people().searchContacts(query=name, readMask="names,emailAddresses,organizations,userDefined").execute()
        contacts = results.get("results", [])
        return contacts[0].get("person") if contacts else None
    except Exception as e:
        print(f"  Error searching contacts: {e}")
        return None

def create_contact(card_data: CardData, account_match: AccountMatch, service) -> str:
    name_parts = card_data.name.split(maxsplit=1)
    given_name = name_parts[0]
    family_name = name_parts[1] if len(name_parts) > 1 else ""
    contact = {
        "names": [{"givenName": given_name, "familyName": family_name}],
        "emailAddresses": [{"value": card_data.email}] if card_data.email else [],
        "phoneNumbers": [{"value": card_data.phone}] if card_data.phone else [],
        "organizations": [{"name": card_data.company, "title": card_data.title}] if card_data.title else [{"name": card_data.company}],
        "addresses": [{"formattedValue": card_data.address}] if card_data.address else [],
        "userDefined": [
            {"key": "Account", "value": account_match.account_name or "Unlinked"},
            {"key": "AccountStatus", "value": account_match.status},
            {"key": "DateAdded", "value": datetime.now().strftime("%Y-%m-%d")},
            {"key": "CardSource", "value": "Email"}
        ]
    }
    result = service.people().createContact(body=contact).execute()
    contact_id = result["resourceName"]
    category = categorize_contact(card_data.email, card_data.company, card_data.title)
    tags = [category]
    add_contact_to_groups(contact_id, card_data.company, card_data.title, service)
    sync_contact_to_mailchimp(card_data, tags)
    return contact_id

def update_contact(contact_id: str, card_data: CardData, account_match: AccountMatch, service) -> None:
    try:
        existing = service.people().get(resourceName=contact_id, personFields="names,emailAddresses,phoneNumbers,organizations,addresses,userDefined").execute()
        updated_contact = {
            "etag": existing["etag"],
            "emailAddresses": [{"value": card_data.email}] if card_data.email else existing.get("emailAddresses", []),
            "phoneNumbers": [{"value": card_data.phone}] if card_data.phone else existing.get("phoneNumbers", []),
            "organizations": [{"name": card_data.company, "title": card_data.title}] if card_data.title else [{"name": card_data.company}],
            "addresses": [{"formattedValue": card_data.address}] if card_data.address else existing.get("addresses", []),
            "userDefined": [
                {"key": "Account", "value": account_match.account_name or "Unlinked"},
                {"key": "AccountStatus", "value": account_match.status},
                {"key": "DateAdded", "value": datetime.now().strftime("%Y-%m-%d")},
                {"key": "CardSource", "value": "Email"}
            ]
        }
        service.people().updateContact(resourceName=contact_id, updatePersonFields="emailAddresses,phoneNumbers,organizations,addresses,userDefined", body=updated_contact).execute()
        category = categorize_contact(card_data.email, card_data.company, card_data.title)
        tags = [category]
        add_contact_to_groups(contact_id, card_data.company, card_data.title, service)
        sync_contact_to_mailchimp(card_data, tags)
        print(f"  -> Updated contact: {card_data.name} switched to {card_data.company}")
    except Exception as e:
        print(f"  Error updating contact: {e}")

def categorize_contact(email: str, company: str, title: str) -> str:
    email_lower = email.lower() if email else ""
    title_lower = title.lower() if title else ""
    if "@waterstoneco.com" in email_lower or "@waterstone" in email_lower:
        return "Waterstone Team"
    if any(word in title_lower for word in ["architect", "designer", "design"]):
        return "A&D"
    return "Vendor/Showroom"

def get_or_create_group(group_name: str, service) -> Optional[str]:
    global _group_cache
    if group_name in _group_cache:
        return _group_cache[group_name]
    try:
        results = service.contactGroups().list().execute()
        groups = results.get("contactGroups", [])
        for group in groups:
            if group.get("name") == group_name:
                _group_cache[group_name] = group["resourceName"]
                return group["resourceName"]
        new_group = service.contactGroups().create(body={"contactGroup": {"name": group_name}}).execute()
        _group_cache[group_name] = new_group["resourceName"]
        return new_group["resourceName"]
    except Exception as e:
        print(f"  Error creating group '{group_name}': {e}")
        return None

def simplify_company_name(company: str) -> str:
    if not company:
        return ""
    company = company.strip()
    first_word = company.split()[0]
    if "frank webb" in company.lower():
        return "Frank Webb"
    return first_word

def extract_role_tags(title: str) -> List[str]:
    if not title:
        return []
    title_lower = title.lower()
    tags = []
    if any(word in title_lower for word in ["sales", "account executive"]):
        tags.append("Sales")
    if any(word in title_lower for word in ["manager", "director", "vp", "president", "owner"]):
        tags.append("Management")
    if any(word in title_lower for word in ["customer service", "customer care", "csr", "coordinator"]):
        tags.append("Customer Service")
    if any(word in title_lower for word in ["designer", "architect"]):
        tags.append("Design")
    return tags

def add_contact_to_groups(contact_id: str, company: str, title: str, service) -> None:
    groups_to_add = []
    if company:
        groups_to_add.append(company)
    role_tags = extract_role_tags(title)
    groups_to_add.extend(role_tags)
    for group_name in groups_to_add:
        group_id = get_or_create_group(group_name, service)
        if group_id:
            try:
                service.contactGroups().members().modify(resourceName=group_id, body={"resourceNamesToAdd": [contact_id]}).execute()
            except Exception as e:
                print(f"  Error adding to group '{group_name}': {e}")

def parse_corrections(email_text: str) -> List[Correction]:
    corrections = []
    for line in email_text.split('\n'):
        if 'CORRECT --->' not in line:
            continue
        name_match = re.search(r'[^\w]*(.+?)\s+-\s+', line)
        if not name_match:
            continue
        name = name_match.group(1).strip()
        company_match = re.search(r'CORRECT\s*--->\s*([^,\n]+)', line)
        correct_company = company_match.group(1).strip() if company_match else None
        emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', line)
        correct_email = emails[1] if len(emails) >= 2 else None
        if correct_company or correct_email:
            corrections.append(Correction(name, correct_company, correct_email))
    return corrections

def apply_corrections(corrections: List[Correction], service) -> int:
    success_count = 0
    for corr in corrections:
        contact = search_contact_by_name(corr.name, service)
        if not contact:
            print(f"  Not found: {corr.name}")
            continue
        existing = service.people().get(resourceName=contact["resourceName"], personFields="names,emailAddresses,organizations,phoneNumbers,addresses,userDefined").execute()
        updated = {
            "etag": existing["etag"],
            "emailAddresses": [{"value": corr.correct_email}] if corr.correct_email else existing.get("emailAddresses", []),
            "organizations": existing.get("organizations", []),
            "phoneNumbers": existing.get("phoneNumbers", []),
            "addresses": existing.get("addresses", []),
            "userDefined": existing.get("userDefined", [])
        }
        if corr.correct_company:
            orgs = updated["organizations"]
            if orgs:
                orgs[0]["name"] = corr.correct_company
            else:
                updated["organizations"] = [{"name": corr.correct_company}]
        try:
            service.people().updateContact(resourceName=contact["resourceName"], updatePersonFields="emailAddresses,organizations,phoneNumbers,addresses,userDefined", body=updated).execute()
            print(f"  Corrected: {corr.name}")
            success_count += 1
        except Exception as e:
            print(f"  Failed to update {corr.name}: {e}")
    return success_count
