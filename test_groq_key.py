"""
Standalone test - checks ONLY whether your Groq key works, nothing else.
Run this after setting GROQ_API_KEY, before running the full project.

    set GROQ_API_KEY=your_key_here      (Windows cmd)
    python3 test_groq_key.py
"""
import os
import json
import urllib.request
import urllib.error

api_key = os.environ.get("GROQ_API_KEY")

print("=" * 50)
if not api_key:
    print("PROBLEM: GROQ_API_KEY is not set in this terminal session.")
    print("Run:  set GROQ_API_KEY=your_key_here")
    print("Then run this script again in the SAME window.")
    raise SystemExit(1)

print(f"Key found. Length: {len(api_key)} characters.")
print(f"Starts with: {api_key[:6]}...")
if not api_key.startswith("gsk_"):
    print("WARNING: Groq keys normally start with 'gsk_'. This one doesn't -")
    print("you may have copied the wrong value from the console.")
print("=" * 50)

body = json.dumps({
    "model": "openai/gpt-oss-120b",
    "messages": [{"role": "user", "content": "Reply with exactly one word: hello"}],
    "max_tokens": 10,
}).encode()

req = urllib.request.Request(
    "https://api.groq.com/openai/v1/chat/completions",
    data=body,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json",
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read())
    print("SUCCESS - the key works.")
    print("Model replied:", payload["choices"][0]["message"]["content"])
except urllib.error.HTTPError as e:
    print(f"FAILED - HTTP {e.code} {e.reason}")
    try:
        error_body = e.read().decode()
        print("Groq's actual error message:")
        print(error_body)
    except Exception:
        pass
    print()
    if e.code == 401:
        print("-> 401 means the key itself is invalid/wrong. Re-copy it from console.groq.com/keys")
    elif e.code == 403:
        print("-> 403 means the request was blocked. Check: is the key active (not revoked)?")
        print("   Does your Groq account need email verification or billing setup?")
    elif e.code == 429:
        print("-> 429 means rate limited - you're out of free quota for now.")
except Exception as e:
    print("FAILED - non-HTTP error (likely a network/firewall issue):")
    print(repr(e))
