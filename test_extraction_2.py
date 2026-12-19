import requests
import os
from dotenv import load_dotenv

load_dotenv(override=True)

URL, KEY = "https://invoice-intelligence-service.onrender.com/extract", os.getenv("SERVICE_API_KEY", "")
tests = {
 "clean":     "Vendor: Sri Lakshmi Traders\nDate: 10/12/2026\nTotal: 4720",
 "future":    "Vendor: Sri Lakshmi Traders\nDate: 15/03/2027\nTotal: 4720",
 "high":      "Vendor: Sri Lakshmi Traders\nDate: 10/12/2026\nTotal: 250000",
 "no_vendor": "Date: 10/12/2026\nTotal: 4720",
 "garbage":   "asdf qwer 123 hello world !!!",
}
for name, text in tests.items():
    r = requests.post(URL, json={"text": text}, headers={"X-API-Key": KEY})
    print(name, r.status_code, r.json())
print("no key", requests.post(URL, json={"text": "x"}).status_code)