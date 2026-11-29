import os
import io
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/drive"]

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


def connect(token_path, creds_path, json_data, filename, folder_id, port=8000):
    creds = None

    # OAuth token
    if token_path:
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            print("[+] Existing token loaded successfully.")

    if not creds or not creds.valid:
        if creds_path and os.path.exists(creds_path):
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=port)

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
            
        # send the search results here
        upload_data(service, json_data, filename, folder_id)

    except HttpError as error:
        # Handle errors from drive API.
        print(f"[!] An error occurred: {error}")

    service.close()

