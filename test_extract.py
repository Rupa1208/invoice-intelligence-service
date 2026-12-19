import os
import json
from time import sleep

import requests
from dotenv import load_dotenv

load_dotenv(override=True)
URL = ("http://127.0.0.1:8000/"
       "extract")
HEADERS = {"X-API-Key": os.getenv("SERVICE_API_KEY", "")}

with open("invoice_texts_extended.json", encoding="utf-8") as f:
    invoices = json.load(f)

results = []
total_points = 0
for item in invoices:
    try:
        r = requests.post(URL, json={"text": item["text"]},headers=HEADERS, timeout=60)
        r.raise_for_status()
        result = r.json()
    except requests.exceptions.RequestException as e:
        print(f"Invoice {item['id']}: request failed - {e}")
        continue
    expected = item["expected"]
    points = 0
    if str(result.get("vendor") or "").lower() == str(expected["vendor"]).lower():
        points += 1
    if result.get("amount") == expected["amount"]:
        points += 1
    if result.get("date") == expected["date"]:
        points += 1
    if result.get("needs_review") == expected["needs_review"]:
        points += 1
    if result.get("tax") == expected.get("tax"):
        points += 1
    if result.get("subtotal") == expected.get("subtotal"):
        points += 1
    total_points += points
    print(f"Invoice {item['id']}: {points}/6  {result}")
    sleep(3)
print(f"Total: {total_points}/{6 * len(invoices)}")