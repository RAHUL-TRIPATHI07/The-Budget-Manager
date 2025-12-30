# test_request.py
import requests, traceback

urls = [
    "https://httpbin.org/get",
    "https://api.ipify.org?format=json",
    "https://example.com"
]

for url in urls:
    print("\n--- Testing:", url)
    try:
        r = requests.get(url, timeout=15)
        print("Status code:", r.status_code)
        print("Response headers:", dict(r.headers))
        # try to parse JSON safely
        try:
            print("JSON body:", r.json())
        except Exception as je:
            print("Could not parse JSON:", type(je).__name__, je)
            # show first 700 characters of text body for inspection
            body = r.text
            print("Body (truncated):", body[:700].replace("\n", "\\n"))
    except Exception as e:
        print("REQUEST ERROR:", type(e).__name__, e)
        traceback.print_exc()
