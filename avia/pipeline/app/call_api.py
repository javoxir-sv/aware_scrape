import requests

def fetch_data(payload):
    url = "http://5.129.250.223:27000/api/v1/search"
    headers = {
            "accept": "*/*",
            "x-response-mode": "inline",
            "x-auto-refresh" : "true",
            "content-type" : "application/json",
            }

    response = requests.post(url=url, headers=headers, json=payload)
    return response

