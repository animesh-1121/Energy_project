import os
import requests
import json

API_KEY = "YOUR_KEY_REDACTED"
MODEL = "text-bison-001"  # use plain model id

if not API_KEY:
    raise SystemExit("Set GENERATIVE_API_KEY in environment before running this script")

url = f"https://generativelanguage.googleapis.com/v1/models/{MODEL}:generateText"
headers = {"Content-Type": "application/json"}
params = {}
# if API key looks like OAuth token, send as Bearer
if str(API_KEY).startswith("ya29."):
    headers["Authorization"] = f"Bearer {API_KEY}"
else:
    params["key"] = API_KEY

body = {"prompt": {"text": "Say hello (debug)"},"temperature":0.2,"maxOutputTokens":64}

print("REQUEST URL:", url)
print("PARAMS preview:", {k: (v[:8] + "..." if k=="key" else v) for k,v in params.items()})
r = requests.post(url, headers=headers, params=params, json=body, timeout=30)
print("STATUS:", r.status_code)
print("RESPONSE TEXT:", r.text)
try:
    print("JSON:", json.dumps(r.json(), indent=2))
except Exception:
    pass