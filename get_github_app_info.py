#!/usr/bin/env python3
"""List GitHub OAuth apps via API pentru a găsi app-ul 3818773 și a obține client_id."""
import subprocess, requests, json, os

# Get gh auth token
r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
token = r.stdout.strip()
print(f"gh token length: {len(token)}")

headers = {
    "Authorization": f"bearer {token}",
    "X-GitHub-Api-Version": "2022-11-28",
    "Accept": "application/vnd.github+json",
}

# List OAuth apps of the authenticated user
print("\n1. Listing OAuth apps via GET /applications ...")
r = requests.get("https://api.github.com/applications", headers=headers, timeout=15)
print(f"   HTTP {r.status_code}")
if r.status_code == 200:
    apps = r.json()
    print(f"   Found {len(apps)} OAuth app(s):")
    target = None
    for a in apps:
        info = {"id": a.get("id"), "name": a.get("name"), "slug": a.get("slug"), "client_id": a.get("client_id")}
        print(f"   - {json.dumps(info)}")
        if str(a.get("id")) == "3818773" or str(a.get("client_id","")) == "3818773":
            target = a
    if target:
        print(f"\n   >>> MATCH! app 3818773 found!")
        print(f"   >>> client_id = {target['client_id']}")
        print(f"   >>> name = {target['name']}")
        print(f"   >>> url = {target.get('url')}")
        # Save to file
        import json as j
        with open("github_app_info.json", "w") as f:
            j.dump({"client_id": target["client_id"], "name": target["name"], "id": target["id"]}, f, indent=2)
        print("\n   Saved to github_app_info.json")
    else:
        print("\n   App 3818773 NOT in list — will try direct URL + browser")
elif r.status_code == 401:
    print("   401 — token invalid, need re-auth")
    # Check gh auth status
    r2 = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
    print("   gh auth status:", r2.stdout[:300], r2.stderr[:300])
elif r.status_code == 404:
    print("   404 — endpoint not found, trying alternate")
    r2 = requests.get("https://api.github.com/user/applications", headers=headers, timeout=15)
    print(f"   /user/applications: HTTP {r2.status_code}")
    if r2.status_code == 200:
        apps = r2.json()
        print(f"   Found {len(apps)} app(s) via /user/applications")
        for a in apps:
            print(f"   - id={a.get('id')} name={a.get('name')} client_id={a.get('client_id')}")

# Also try direct access to app by ID (browser session needed for secret)
print("\n2. Checking direct app URL access ...")
r = requests.get(f"https://api.github.com/applications/3818773", headers=headers, timeout=15)
print(f"   /applications/3818773: HTTP {r.status_code}")
if r.status_code == 200:
    print(f"   {json.dumps(r.json()[:300])}")
