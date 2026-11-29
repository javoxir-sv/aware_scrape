import os
import json
import time
import random
import logging
import schedule
from datetime import datetime
from datetime import date, timedelta
from dotenv import load_dotenv

from get_csrf import get_csrf_token
from fetch_data import fetch_data
from google_api import connect
from pathlib import Path

load_dotenv() 

# creates a logging directory if not exists
directory = Path("logs/")
directory.mkdir(parents=True, exist_ok=True)
file = Path("logs/app.log")
file.touch(exist_ok=True)

# fkcing log everything
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/app.log")
    ]
)

logger = logging.getLogger(__name__)

def main(
        creds_path, token_path,
        folder_id, next_xdays, port,
    ):
    start = time.time()

    logger.info("Starting scheduled task...")

    today = date.today()
    next_days = [
        (today + timedelta(days=i)).isoformat()
        for i in range(1, next_xdays+1)
    ]
    print(f"[-] Taking the results for the next {next_xdays} days.")

    # Construct payload
    depStationCode = "2900700"
    arvStationCode = "2900000"
    routeType = "INTERCITY"
    # depDate = "2026-12-22"
    payloads = []
    for depDate in next_days:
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
        payloads.append(payload)

    # Getting the saved CSRF token
    print("[-] Loading the saved CSRF token if exists...")
    if os.path.isfile("session/csrf.json"):
        with open("session/csrf.json", "r") as f:
            csrf_json = json.load(f)
        csrf_token = csrf_json["XSRF-TOKEN"]
    else:
        print("[-] Saved CSRF token doesn't exist, issuing new CSRF token...")
        csrf_token = get_csrf_token()

    wait_time = random.uniform(2, 6)
    print(f"[-] Waiting {wait_time} seconds to not to trigger anything...")
    time.sleep(wait_time)

    # Establishing connections with the server and getting the data
    results = []
    now = datetime.now().isoformat()
    def get_data(csrf_token, payload, i):
        if i <= 1:
            print("[-] Retrieving query data...")
            response = fetch_data(csrf_token, payload)
            print("[-] Status code:", response.status_code)

            # Collect the next x days query results
            if response.status_code == 200:
                filename = f"search_res_{now}.json"
                result_for = payload["directions"]["forward"]["date"]
                json_data = json.dumps(response.json(), indent=4)
                meta_data = {
                        "filename": filename,
                        "on_day_x": result_for,
                        "data": json_data,
                }
                results.append(meta_data)

            elif response.status_code in (400, 401, 403, 419):
                print("[!] Possible CSRF token expiration. Issuing new CSRF token...")
                csrf_token = get_csrf_token()
                print("[-] Re-tring to get the data...")
                get_data(csrf_token, payload, i)
            else:
                print("[!] Failed to establish communication with the backend api, can't be helped.")
        else:
            print("[!] Failed to establish communication with the backend api, can't be helped.")
            exit()

    for payload in payloads:
        wait_time = random.uniform(1, 4)
        time.sleep(wait_time)
        get_data(csrf_token, payload, i=0)

    print("[-] Loading Google Drive module.")
    connect(
        creds_path=creds_path,
        token_path=token_path,
        folder_id=folder_id,
        next_xdays_data=results,
        port=port,
    )
    runtime = time.time() - start
    print(f"[-] Total runtime: {runtime:.2f} seconds.")
    logger.info("Task executed successfully!")


if __name__ == "__main__":
    logger.info("Scheduler started!")
    main(
            creds_path = os.getenv("CREDS_PATH"),
            token_path = os.getenv("TOKEN_PATH"),
            folder_id = os.getenv("DRIVE_FOLDER_ID"),
            next_xdays = int(os.getenv("NEXT_XDAYS", 5)), 
            port = int(os.getenv("OAUTH_PORT", 8000)),
    )
    inteval = int(os.getenv("SCHEDULE_INTERVAL", 30))
    schedule.every(inteval).minutes.do(main,
            creds_path = os.getenv("CREDS_PATH"),
            token_path = os.getenv("TOKEN_PATH"),
            folder_id = os.getenv("DRIVE_FOLDER_ID"),
            next_xdays = int(os.getenv("NEXT_XDAYS", 5)), 
            port = int(os.getenv("OAUTH_PORT", 8000)),
        )

    while True:
        schedule.run_pending()
        time.sleep(10)

