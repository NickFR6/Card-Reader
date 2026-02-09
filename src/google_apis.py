# src/google_apis.py

"""Google APIs integration for Gmail, Sheets, and Drive - Functions only."""

import base64
import os
import re
import sys
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import io

from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload
from google_auth_oauthlib.flow import InstalledAppFlow

CONFIG = {
    "user_sheet_id": "1sXptdApaUFs1a7RBoNflbJ97FDH6z8EkVWtBgsfFFr8",
    "template_sheet_id": "1BfDpUnEQEjFrYzwu4lPr-a9QRAEt5lHunh4-ttWSmA8",
    "nick_folder_id": "1EIOzrkDulz3XdYosaWBFr5XideIbBd1s",
    "jodi_folder_id": "1LwB0hluRfrEyVZDe8BK4Vck_opY8RUUM",
    "service_account_path": "config/service-account.json",
    "scopes": [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/spreadsheets",
        'https://www.googleapis.com/auth/gmail.modify',
        "https://www.googleapis.com/auth/drive",
        "https://www.googleapis.com/auth/contacts"
    ]
}

def run_authentication_flow():
    """Runs the interactive authentication flow ONE TIME."""
    if os.path.exists('gmail_token.json'):
        print("INFO: gmail_token.json already exists. Delete it to re-authenticate.")
        return
    if not os.path.exists('gmail_credentials.json'):
        raise FileNotFoundError("FATAL: gmail_credentials.json not found. Cannot authenticate.")
    flow = InstalledAppFlow.from_client_secrets_file('gmail_credentials.json', CONFIG["scopes"])
    creds = flow.run_local_server(port=0)
    with open('gmail_token.json', 'w') as token:
        token.write(creds.to_json())
    print("\nSUCCESS: gmail_token.json created. You can now run the main application.")

def get_user_credentials() -> Optional[Credentials]:
    """Loads user credentials from the token file for ALL services."""
    token_file = 'gmail_token.json'
    if not os.path.exists(token_file):
        print("\nFATAL: gmail_token.json not found.")
        print("Please run 'python src/main.py --authenticate' first to log in.")
        return None
    return Credentials.from_authorized_user_file(token_file, CONFIG["scopes"])

# --- UNIFIED SERVICE CREATION ---
# All services will now use the user's credentials
def get_gmail_service():
    creds = get_user_credentials()
    if not creds: sys.exit(1) 
    return build("gmail", "v1", credentials=creds)

def get_sheets_service():
    creds = get_user_credentials()
    if not creds: sys.exit(1)
    return build("sheets", "v4", credentials=creds)

def get_drive_service():
    creds = get_user_credentials()
    if not creds: sys.exit(1)
    return build("drive", "v3", credentials=creds)

def get_contacts_service():
    creds = get_user_credentials()
    if not creds: sys.exit(1)
    return build("people", "v1", credentials=creds)

# --- The rest of the file is the same ---
def check_new_emails(query: str = "is:unread") -> List[Dict]:
    try:
        gmail_service = get_gmail_service()
        results = gmail_service.users().messages().list(userId="me", q=query).execute()
        return results.get("messages", [])
    except HttpError as e:
        print(f"Gmail API error: {e}"); return []

def get_email_details(message_id: str) -> Dict:
    try:
        gmail_service = get_gmail_service()
        return gmail_service.users().messages().get(userId="me", id=message_id).execute()
    except HttpError as e:
        print(f"Error getting email details for ID {message_id}: {e}"); return {}

def extract_email_attachments(message_id: str) -> List[tuple]:
    attachments = []
    try:
        gmail_service = get_gmail_service()
        message = get_email_details(message_id)
        if not message: return attachments
        parts = message.get("payload", {}).get("parts", [])
        for part in parts:
            if part.get("filename"):
                attachment_id = part.get("body", {}).get("attachmentId")
                if attachment_id:
                    attachment = gmail_service.users().messages().attachments().get(
                        userId="me", messageId=message_id, id=attachment_id
                    ).execute()
                    data = base64.urlsafe_b64decode(attachment["data"])
                    attachments.append((data, part["filename"], part["mimeType"]))
    except HttpError as e:
        print(f"Error extracting attachments from email ID {message_id}: {e}")
    return attachments

def get_email_text(message: Dict) -> str:
    payload = message.get("payload", {})
    def clean_html(html_text: str) -> str:
        text = re.sub(r'<(script|style).*?>.*?</\1>', '', html_text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    def find_text_in_parts(parts: List[Dict]) -> tuple:
        plain_text, html_text = "", ""
        for part in parts:
            if "parts" in part:
                p, h = find_text_in_parts(part["parts"])
                plain_text += p; html_text += h
            elif part.get("mimeType") == "text/plain":
                body_data = part.get("body", {}).get("data")
                if body_data: plain_text += base64.urlsafe_b64decode(body_data).decode("utf-8", "ignore")
            elif part.get("mimeType") == "text/html":
                body_data = part.get("body", {}).get("data")
                if body_data: html_text += base64.urlsafe_b64decode(body_data).decode("utf-8", "ignore")
        return plain_text, html_text
    plain, html = find_text_in_parts(payload.get("parts", []))
    return plain.strip() if plain.strip() else clean_html(html.strip())

def get_sender_email(message: Dict) -> str:
    headers = message.get("payload", {}).get("headers", [])
    for header in headers:
        if header.get("name", "").lower() == "from":
            from_header = header.get("value", "")
            match = re.search(r'<(.+?)>', from_header)
            return match.group(1) if match else from_header
    return ""

def mark_email_read(message_id: str):
    try:
        gmail_service = get_gmail_service()
        gmail_service.users().messages().modify(
            userId="me", id=message_id, body={"removeLabelIds": ["UNREAD"]}
        ).execute()
    except HttpError as e:
        print(f"Error marking email ID {message_id} as read: {e}")

def get_user_data(user_email: str) -> Optional[Dict]:
    try:
        sheets_service = get_sheets_service()
        result = sheets_service.spreadsheets().values().get(
            spreadsheetId=CONFIG["user_sheet_id"], range="Sheet1"
        ).execute()
        values = result.get("values", [])
        if not values or len(values) < 2: return None
        header = [h.lower().strip() for h in values[0]]
        try:
            email_col, name_col, amex_col, auto_col, storage_col = (
                header.index("useremail"), header.index("username"),
                header.index("useramexlast4"), header.index("autoallowance"),
                header.index("storage_amount")
            )
        except ValueError as e:
            print(f"Missing required column in User Data sheet: {e}"); return None
        for row in values[1:]:
            if len(row) > email_col and row[email_col].strip().lower() == user_email.strip().lower():
                name = row[name_col] if len(row) > name_col else ""
                amex_last4 = row[amex_col] if len(row) > amex_col else ""
                auto_allowance = float(row[auto_col]) if len(row) > auto_col and row[auto_col] else 0.0
                storage_amount = float(row[storage_col]) if len(row) > storage_col and row[storage_col] else 0.0
                drive_folder_id = CONFIG["nick_folder_id"] if "nick" in user_email.lower() else CONFIG["jodi_folder_id"]
                return {
                    "email": user_email, "name": name, "amex_last4": amex_last4,
                    "auto_allowance": auto_allowance, "storage_amount": storage_amount,
                    "drive_folder_id": drive_folder_id
                }
        return None
    except HttpError as e:
        print(f"Error getting user data: {e}"); return None

def save_to_drive(file_data: bytes, filename: str, folder_id: str, mimetype: str) -> Optional[str]:
    try:
        drive_service = get_drive_service()
        file_metadata = {"name": filename, "parents": [folder_id]}
        media = MediaIoBaseUpload(io.BytesIO(file_data), mimetype=mimetype, resumable=True)
        file = drive_service.files().create(
            body=file_metadata, media_body=media, fields="id"
        ).execute()
        return file.get("id")
    except HttpError as e:
        print(f"Error uploading {filename} to Drive: {e}"); return None

def get_template_data() -> bytes:
    try:
        drive_service = get_drive_service()
        request = drive_service.files().export_media(
            fileId=CONFIG["template_sheet_id"],
            mimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        return request.execute()
    except HttpError as e:
        print(f"Error downloading Excel template: {e}"); return b""

def get_drive_files_in_folder(folder_id: str) -> List[Dict]:
    try:
        drive_service = get_drive_service()
        results = drive_service.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields="files(id, name, mimeType)"
        ).execute()
        return results.get("files", [])
    except HttpError as e:
        print(f"Error listing files in folder {folder_id}: {e}"); return []

def cleanup_old_files(folder_id: str, days_old: int = 90) -> int:
    print(f"  -> Checking for files older than {days_old} days in folder {folder_id}...")
    try:
        drive_service = get_drive_service()
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.isoformat() + "Z"
        query = f"'{folder_id}' in parents and trashed=false and createdTime < '{cutoff_str}'"
        results = drive_service.files().list(q=query, fields="files(id, name)").execute()
        files_to_delete = results.get("files", [])
        if not files_to_delete:
            print("  -> No old files found to delete."); return 0
        deleted_count = 0
        for file in files_to_delete:
            try:
                drive_service.files().delete(fileId=file["id"]).execute()
                deleted_count += 1
            except HttpError as e:
                print(f"    -> Could not delete file {file['name']}: {e}"); continue
        print(f"  -> Successfully cleaned up {deleted_count} old file(s).")
        return deleted_count
    except HttpError as e:
        print(f"Error during old file cleanup: {e}"); return 0

def send_email(to_email: str, subject: str, body: str, attachments: List[tuple] = None):
    try:
        import email.mime.multipart; import email.mime.base; import email.mime.text; import email.encoders
        gmail_service = get_gmail_service()
        msg = email.mime.multipart.MIMEMultipart()
        msg['From'] = 'waterstoneexpenses@gmail.com'; msg['To'] = to_email; msg['Subject'] = subject
        msg.attach(email.mime.text.MIMEText(body, 'plain'))
        if attachments:
            for attachment_data, filename, mimetype in attachments:
                main_type, sub_type = mimetype.split('/', 1)
                attachment = email.mime.base.MIMEBase(main_type, sub_type)
                attachment.set_payload(attachment_data)
                email.encoders.encode_base64(attachment)
                attachment.add_header('Content-Disposition', f'attachment; filename="{filename}"')
                msg.attach(attachment)
        raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        gmail_service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
        print(f"Email sent to {to_email}")
    except Exception as e:
        print(f"Error sending email: {e}")