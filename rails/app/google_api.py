import os
import io
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError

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
            "name": f"{filename}.json",
            "parents": [folder_id],
    }

    file = (
        service.files()
        .create(body=metadata, media_body=media, fields="id, name, parents")
        .execute()
    )
    print(f'[+] File with ID: "{file.get("id")}" has been uploaded.')


def connect(
        creds_path,
        token_path,
        folder_id,
        next_xdays_data,
        port):

    creds = None
    # OAuth token
    if token_path:
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            print("[+] Existing token loaded successfully.")

    if not creds or not creds.valid:
        if creds_path and os.path.exists(creds_path):
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=port, open_browser=False)

            save_path = os.path.join(os.path.dirname(creds_path), "token.json")
            with open(save_path, "w") as token_file:
                token_file.write(creds.to_json())
            print(
                f"[+] Authentication successful.\n[+] New token saved to: {
                    save_path
                }\n[-] You can reuse the token, it expires at around ~1 hour."
            )
        else:
            print(
                "[!] Error: Valid credentials.json required for first-time authentication."
            )
            print("[!] Use --credentials <path_to_json> to provide it.")
            return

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


