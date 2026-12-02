import os
import json
import time
import random
import logging
import schedule
from datetime import datetime
from datetime import date, timedelta
from dotenv import load_dotenv
from pathlib import Path

from call_api import fetch_data
from google_api import connect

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
        origin, destination,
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
    payloads = []
    for dep_date in next_days:
        payload = {
          "origin": origin,
          "destination": destination,
          "date": dep_date
        }
        payloads.append(payload)


    wait_time = random.uniform(2, 6)
    print(f"[-] Waiting {wait_time:.4f} seconds to not to trigger anything...")
    time.sleep(wait_time)

    # Establishing connections with the server and getting the data
    results = []
    now = datetime.now().isoformat()
    def get_data(payload, i):
        if i <= 1:
            print("[-] Retrieving query data...")
            response = fetch_data(payload)
            print("[-] Status code:", response.status_code)

            # Collect the next x days query results
            if response.status_code == 200:
                filename = f"search_res_{now}.json"
                result_for = payload["date"]
                json_data = json.dumps(response.json(), indent=4, ensure_ascii=False)
                # IF YOU WANT TO PROCESS THE DATA ADD THE PROCESSING MODULE HERE
                meta_data = {
                        "filename": filename,
                        "on_day_x": result_for,
                        "data": json_data,
                }
                results.append(meta_data)

            else:
                print(f"[!] Error: {response.json()['error']}")
                # print("[!] Failed to establish communication with the backend api, can't be helped.")
        else:
            print("[!] Failed to establish communication with the backend api, can't be helped.")
            exit()

    for payload in payloads:
        wait_time = random.uniform(4, 6)
        time.sleep(wait_time)
        get_data(payload, i=0)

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
            origin = os.getenv("ORIGIN"),
            destination = os.getenv("DESTINATION"),
            creds_path = os.getenv("CREDS_PATH"),
            token_path = os.getenv("TOKEN_PATH"),
            folder_id = os.getenv("DRIVE_FOLDER_ID"),
            next_xdays = int(os.getenv("NEXT_X_DAYS", 5)), 
            port = int(os.getenv("OAUTH_PORT", 8000)),
    )
    inteval = int(os.getenv("SCHEDULE_INTERVAL", 30))
    schedule.every(inteval).minutes.do(main,
            origin = os.getenv("ORIGIN"),
            destination = os.getenv("DESTINATION"),
            creds_path = os.getenv("CREDS_PATH"),
            token_path = os.getenv("TOKEN_PATH"),
            folder_id = os.getenv("DRIVE_FOLDER_ID"),
            next_xdays = int(os.getenv("NEXT_XDAYS", 5)), 
            port = int(os.getenv("OAUTH_PORT", 8000)),
        )

    while True:
        schedule.run_pending()
        time.sleep(10)

