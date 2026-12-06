import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("ZHIHU_ACCESS_SECRET")

print("Testing Zhihu API connection...")

timestamp = str(int(time.time()))

headers = {
    "Authorization": f"Bearer {key}",
    "X-Request-Timestamp": timestamp,
    "Content-Type": "application/json"
}

# Correct endpoint and correct parameter name
url = "https://developer.zhihu.com/api/v1/content/zhihu_search"
params = {
    "Query": "德国 外贸 样品",   # Must be "Query", not "q"
    "Count": 2
}

response = requests.get(url, headers=headers, params=params)

print(f"Status code: {response.status_code}")
print(f"Content-Type: {response.headers.get('Content-Type')}")

if response.status_code == 200:
    try:
        data = response.json()
        print("✅ SUCCESS! The key works, and the response is valid JSON.")
        print("Keys in response:", list(data.keys()))
        # Show a small snippet of the actual data
        print(str(data)[:600] + "...")
    except requests.exceptions.JSONDecodeError:
        print("⚠️ Status was 200, but the body is NOT JSON. Here is the raw response:")
        print(response.text[:500])
else:
    print(f"❌ ERROR {response.status_code}: {response.text}")