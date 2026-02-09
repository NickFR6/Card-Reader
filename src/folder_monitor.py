# src/folder_monitor.py

"""Monitor folder for business card images and process them."""

import os
import shutil
from pathlib import Path
from typing import List, Tuple
from datetime import datetime

def get_image_files(folder_path: str) -> List[str]:
    """
    Get all image files from folder.

    Supported formats: jpg, jpeg, png, gif, bmp
    """
    if not os.path.exists(folder_path):
        return []

    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp'}
    image_files = []

    try:
        for filename in os.listdir(folder_path):
            file_path = os.path.join(folder_path, filename)
            if os.path.isfile(file_path):
                ext = Path(filename).suffix.lower()
                if ext in image_extensions:
                    image_files.append(file_path)

        return sorted(image_files)

    except Exception as e:
        print(f"Error reading folder {folder_path}: {e}")
        return []

def move_to_processed(file_path: str, processed_folder: str) -> bool:
    """
    Move processed image to processed folder with timestamp.

    Returns True if successful, False otherwise.
    """
    try:
        if not os.path.exists(processed_folder):
            os.makedirs(processed_folder)

        filename = os.path.basename(file_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(filename)

        # Add timestamp to avoid overwrites
        new_filename = f"{name}_{timestamp}{ext}"
        dest_path = os.path.join(processed_folder, new_filename)

        shutil.move(file_path, dest_path)
        return True

    except Exception as e:
        print(f"  Error moving {file_path}: {e}")
        return False

def process_folder_images(
    incoming_folder: str,
    processed_folder: str,
    card_processor_func,
    account_matcher_func,
    contact_handler_func,
    accounts_df,
    contacts_service
) -> List[dict]:
    """
    Process all images in incoming folder.

    Returns list of processed card results.
    """
    image_files = get_image_files(incoming_folder)

    if not image_files:
        return []

    print(f"\n[FOLDER] Found {len(image_files)} card image(s) in {incoming_folder}")

    processed_cards = []

    for file_path in image_files:
        filename = os.path.basename(file_path)
        print(f"  -> Processing: {filename}")

        try:
            # Read image file
            with open(file_path, 'rb') as f:
                image_bytes = f.read()

            # Extract card data
            card_data = card_processor_func(image_bytes)
            if not card_data:
                print(f"  [FAIL] Could not extract data from {filename}")
                move_to_processed(file_path, processed_folder)
                continue

            print(f"  [OK] Extracted: {card_data.name} from {card_data.company}")

            # Match to accounts
            account_match = account_matcher_func(
                card_data.company,
                card_data.address or "",
                accounts_df
            )

            print(f"  -> Account match: {account_match.account_name or 'None'} "
                  f"({account_match.confidence:.0%} confidence, {account_match.status})")

            # Handle contact (Musical Chairs logic)
            action = contact_handler_func(card_data, account_match, contacts_service)

            print(f"  -> Contact {action.action}: {action.person_name}")

            processed_cards.append({
                "card_data": card_data,
                "account_match": account_match,
                "action": action,
                "filename": filename
            })

            # Move to processed folder
            move_to_processed(file_path, processed_folder)

        except Exception as e:
            print(f"  [ERROR] Failed to process {filename}: {e}")
            # Don't move failed files so user can retry
            continue

    return processed_cards
