# PATCH for contact_manager.py
# Replace the get_or_create_group function (lines 227-259) with this:

def get_or_create_group(group_name: str, service) -> Optional[str]:
    """Get existing contact group or create new one."""
    global _group_cache

    if group_name in _group_cache:
        return _group_cache[group_name]

    try:
        results = service.contactGroups().list().execute()
        groups = results.get("contactGroups", [])

        # Case-insensitive search
        for group in groups:
            if group.get("name", "").lower() == group_name.lower():
                _group_cache[group_name] = group["resourceName"]
                return group["resourceName"]

        # Create new group
        new_group = service.contactGroups().create(
            body={"contactGroup": {"name": group_name}}
        ).execute()
        _group_cache[group_name] = new_group["resourceName"]
        return new_group["resourceName"]

    except Exception as e:
        # 409 = already exists, silently skip
        if "409" in str(e) or "already exists" in str(e).lower():
            return None
        print(f"  Error with group '{group_name}': {e}")
        return None
