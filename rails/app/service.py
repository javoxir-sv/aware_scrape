import os
import json
import time
from datetime import datetime
from dotenv import load_dotenv

from get_csrf import get_csrf_token
from fetch_data import fetch_data
from google_api import connect

load_dotenv() 


def main(
        creds_path,
        token_path,
        folder_id,
        ):

    # Construct payload
    depDate = "2026-12-22"
    depStationCode = "2900700"
    arvStationCode = "2900000"
    routeType = "INTERCITY"

    payload = {
            "directions":{
                "forward":{
                    "date": depDate,
                    "depStationCode":depStationCode,
                    "arvStationCode":arvStationCode,
                    }
                },
            "routeType":routeType
            }

    # Getting the saved CSRF token
    print("[-] Loading the saved CSRF token if exists...")
    if os.path.isfile("session/csrf.json"):
        with open("session/csrf.json", "r") as f:
            csrf_json = json.load(f)
        csrf_token = csrf_json["XSRF-TOKEN"]
    else:
        print("[-] Saved CSRF token doesn't exist, issuing new CSRF token...")
        csrf_token = get_csrf_token()

    print(f"[-] Waiting {5} seconds to not to trigger anything...")
    time.sleep(5)

    # Establishing connections with the server and getting the data
    now = datetime.now().isoformat()
    def get_data(csrf_token, i):
        if i <= 1:
            print("[-] Making a post request to the backend api...")
            response = fetch_data(csrf_token, payload)
            print("[-] Status code:", response.status_code)

            # Pass the response json to google_api
            if response.status_code == 200:
                json_data = json.dumps(response.json(), indent=4)
                filename = f"search_res_{now}.json"
                print(f"[+] Passing {filename} to google_api module.")
                connect(creds_path=creds_path, token_path=token_path, folder_id=folder_id, filename=filename, json_data=json_data)

            elif response.status_code in (400, 401, 403, 419):
                print("[!] Possible CSRF token expiration. Issuing new CSRF token...")
                csrf_token = get_csrf_token()
                print("[-] Re-tring to get the data...")
                get_data(csrf_token, i)
            else:
                print("[!] Failed to establish communication with the backend api, can't be helped.")
        else:
            print("[!] Failed to establish communication with the backend api, can't be helped.")
            exit()

    get_data(csrf_token, i=0)


if __name__ == "__main__":
    start = time.time()
    main(
            creds_path = "session/credentials.json",
            token_path = "session/token.json",
            folder_id = os.getenv("DRIVE_FOLDER_ID"),
    )
    runtime = time.time() - start
    print(f"[-] Total runtime: {runtime:.2f} seconds.")

