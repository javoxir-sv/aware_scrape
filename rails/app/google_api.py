import os
import io
from pathlib import Path
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request

SCOPES = ["https://www.googleapis.com/auth/drive"]

def get_or_create_folder(
    service,
    name,
    parent_id,
):
    clauses = [
        f"name = '{name}'",
        "mimeType = 'application/vnd.google-apps.folder'",
        "trashed = false",
    ]
    clauses.append(f"'{parent_id}' in parents")

    query = " and ".join(clauses)
    results = (
        service.files()
        .list(
            q=query,
            pageSize=10,
            fields="files(id, name)",
        )
        .execute()
    )

    existing = results.get("files", [])
    if existing:
        return existing[0]["id"]

    metadata = {
        "name": name,
        "parents" : [parent_id],
        "mimeType": "application/vnd.google-apps.folder",
    }

    created = (
        service.files()
        .create(body=metadata, fields="id")
        .execute()
    )
    return created["id"]


# this is where the most communication happens saving, getting, doing the json part
def upload_data(service, json_data, filename, folder_id):
    stream = io.BytesIO(json_data.encode("utf-8"))
    media = MediaIoBaseUpload(stream, mimetype="application/json", resumable=True)

    metadata = {
            "name": filename,
            "parents": [folder_id],
    }

    file = (
        service.files()
        .create(body=metadata, media_body=media, fields="id, name, parents")
        .execute()
    )
    print(f'[+] File with ID: "{file.get("id")}" has been uploaded.')


def load_or_refresh_creds(creds_path, token_path, scopes, port):
    creds = None
    token_file_path = Path(token_path) if token_path else None
    token_updated = False

    if token_file_path and token_file_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_file_path), scopes)
        print("[+] Existing token loaded successfully.")

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            token_updated = True
            print("[+] Access token refreshed.")
        except RefreshError as exc:
            print(f"[!] Token refresh failed ({exc}); re-authenticating.")
            creds = None

    if not creds or not creds.valid:
        if creds_path and Path(creds_path).exists():
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), scopes)
            creds = flow.run_local_server(port=port, open_browser=False)
            token_updated = True
            print("[+] Authentication successful.")
        else:
            print("[!] Error: Valid credentials.json required for first-time authentication.")
            return None

    if token_updated and token_file_path:
        token_file_path.parent.mkdir(parents=True, exist_ok=True)
        token_file_path.write_text(creds.to_json())
        print(f"[+] Refreshed token saved to: {token_file_path}")

    return creds


def connect(
        creds_path,
        token_path,
        folder_id,
        next_xdays_data,
        port):


    # OAuth token
    creds = load_or_refresh_creds(
            creds_path=creds_path,
            token_path=token_path,
            scopes=SCOPES,
            port=port)

    # API communication
    try:
        service = build("drive", "v3", credentials=creds)
        print("[+] Service built successfully.")

    except HttpError as error:
        # Handle errors from drive API.
        print(f"[!] An error occurred: {error}")
        exit()

    for day_x in next_xdays_data:
        folder_name = day_x["on_day_x"]
        filename = day_x["filename"]
        json_data = day_x["data"]

        sub_folder_id = get_or_create_folder(service=service, name=folder_name, parent_id=folder_id)

        # Upload the search results on curresponding folder
        upload_data(service, json_data, filename, sub_folder_id)

    print("[-] Finished uploading all the query results to Google Drive.")
    service.close()


