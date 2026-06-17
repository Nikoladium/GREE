import os
import sys
from dotenv import load_dotenv
import requests

load_dotenv(override=True)
url = os.getenv('TURSO_URL')
token = os.getenv('TURSO_AUTH_TOKEN')
if url.startswith('libsql://'):
    url = 'https://' + url.removeprefix('libsql://')
url = url + '/v2/pipeline'

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

# List tables
data = {
    "requests": [
        {"type": "execute", "stmt": {"sql": "SELECT name FROM sqlite_master WHERE type='table'", "args": []}}
    ]
}
resp = requests.post(url, headers=headers, json=data).json()
tables = [row["value"] for r in resp["results"][0]["response"]["result"]["rows"] for row in r]

print("Tables found:", tables)

drop_requests = []
for table in tables:
    if table != "sqlite_sequence":
        drop_requests.append({"type": "execute", "stmt": {"sql": f"DROP TABLE {table}", "args": []}})

if drop_requests:
    resp = requests.post(url, headers=headers, json={"requests": drop_requests})
    print("Drop results:", resp.text)
else:
    print("No tables to drop.")
