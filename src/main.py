# src/main.py

"""Main orchestration script for the business card reader system."""

import asyncio
import os
import sys
from typing import List, Dict

from dotenv import load_dotenv
load_dotenv()

from datetime import datetime

from google_apis import (
    run_authentication_flow,
    check_new_emails,
    get_email_details,
    extract_email_attachments,
    get_sender_email,
    get_email_text,
    mark_email_read,
    get_contacts_service,
    send_email
)
from card_processor import extract_card_data
from account_matcher import load_accounts_csv, match_account
from contact_manager import handle_contact, parse_corrections, apply_corrections
from folder_monitor import process_folder_images

currently_processing = set()
INCOMING_FOLDER = "C:\\CardReader\\incoming_cards"
PROCESSED_FOLDER = "C:\\CardReader\\processed_cards"

def process_correction_email(message_id: str):
    """Process email with corrections to previously processed cards."""
    print(f"\n--- Processing Correction Email ID: {message_id} ---")

    try:
        message = get_email_details(message_id)
        if not message:
            return

        sender_email = get_sender_email(message)
        email_text = get_email_text(message)

        # Parse corrections from email
        corrections = parse_corrections(email_text)
        if not corrections:
            print("  ⚠️ No valid corrections found in email")
            return

        print(f"  Found {len(corrections)} correction(s) to apply")

        # Apply corrections
        service = get_contacts_service()
        success_count = apply_corrections(corrections, service)

        # Send confirmation
        send_email(
            sender_email,
            f"✅ Corrections Applied - {success_count}/{len(corrections)} contacts updated",
            f"Applied {success_count} out of {len(corrections)} corrections.\n\n"
            f"All changes synced to Google Contacts."
        )

    except Exception as e:
        print(f"Error processing correction email: {e}")
    finally:
        mark_email_read(message_id)
        print(f"--- Finished Processing Correction Email ---")

def process_card_email(message_id: str):
    """Process email with business card attachments."""
    global currently_processing

    if message_id in currently_processing:
        return

    currently_processing.add(message_id)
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

            print(f"  -> Processing attachment: {filename}")

            # Step 1: Extract card data using LLM vision
            card_data = extract_card_data(file_data)
            if not card_data:
                print(f"  [FAIL] Could not extract data from {filename}")
                send_error_email(filename, "Could not read card", sender_email)
                continue

            print(f"  [OK] Extracted: {card_data.name} from {card_data.company}")

            # Step 2: Match to accounts
            account_match = match_account(
                card_data.company,
                card_data.address or "",
                accounts_df
            )

            print(f"  -> Account match: {account_match.account_name or 'None'} "
                  f"({account_match.confidence:.0%} confidence, {account_match.status})")

            # Step 3: Handle contact (Musical Chairs logic)
            action = handle_contact(card_data, account_match, contacts_service)

            print(f"  -> Contact {action.action}: {action.person_name}")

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
        currently_processing.remove(message_id)
        print(f"--- Finished Processing Email ID: {message_id} ---")

async def email_monitoring_loop():
    """Monitor both email and local folder for business cards."""
    print("Business Card Reader monitoring started. Checking every 60 seconds...", flush=True)
    print(f"  Email: Monitoring {os.getenv('MONITORED_EMAIL')}", flush=True)
    print(f"  Folder: Monitoring {INCOMING_FOLDER}", flush=True)
    print(f"  Drop card images into: {INCOMING_FOLDER}", flush=True)
    print("", flush=True)

    while True:
        try:
            timestamp = datetime.now().strftime('%H:%M:%S')
            print(f"[{timestamp}] Checking for new cards...", flush=True)

            # Check email for new cards and corrections
            messages = check_new_emails(query="is:unread")
            if messages:
                print(f"\n[EMAIL] Found {len(messages)} new email(s).")
                for message in messages:
                    if message["id"] not in currently_processing:
                        # Check if correction email
                        msg_details = get_email_details(message["id"])
                        email_text = get_email_text(msg_details)

                        if "CORRECT --->" in email_text:
                            process_correction_email(message["id"])
                        elif extract_email_attachments(message["id"]):
                            process_card_email(message["id"])
                        else:
                            mark_email_read(message["id"])

            # Check folder for new card images
            accounts_df = load_accounts_csv()
            contacts_service = get_contacts_service()

            processed_cards = process_folder_images(
                INCOMING_FOLDER,
                PROCESSED_FOLDER,
                extract_card_data,
                match_account,
                handle_contact,
                accounts_df,
                contacts_service
            )

            if processed_cards:
                print(f"[FOLDER] Processed {len(processed_cards)} card(s) from folder")

            print(f"[{datetime.now().strftime('%H:%M:%S')}] Waiting 60 seconds...", flush=True)
            await asyncio.sleep(60)

        except Exception as e:
            print(f"Error in monitoring loop: {e}")
            import traceback
            traceback.print_exc()
            await asyncio.sleep(120)

def send_confirmation_email(processed_cards: List[Dict], user_email: str):
    """Send confirmation email after processing business cards."""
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
    print(f"  -> Sent confirmation email to {user_email}")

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

if __name__ == "__main__":
    print("Starting Business Card Reader...", flush=True)

    if len(sys.argv) > 1 and sys.argv[1] == '--authenticate':
        print("Running Authentication Flow...")
        print("IMPORTANT: This will request access to Gmail AND Google Contacts")
        run_authentication_flow()
    else:
        # Check required environment variables
        required_vars = ["ANTHROPIC_API_KEY", "GOOGLE_AI_API_KEY"]
        for var in required_vars:
            if not os.getenv(var):
                print(f"WARNING: Environment variable '{var}' not set.", flush=True)

        print("Initializing...", flush=True)
        try:
            # CRITICAL: Windows requires WindowsSelectorEventLoopPolicy
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
            print("Starting monitoring loop...", flush=True)
            asyncio.run(email_monitoring_loop())
        except KeyboardInterrupt:
            print("\nShutting down Business Card Reader system.")
