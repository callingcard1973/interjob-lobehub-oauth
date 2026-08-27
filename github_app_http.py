#!/usr/bin/env python3
"""
Încearcă să extrage GitHub OAuth App details (client_id, redirect_uris) din pagina
HTML https://github.com/settings/applications/3818773 prin gh token (classic PAT).
GitHub API REST are 404 pe /applications/{id} (folosește slug nu numeric), 
GraphQL nu are oauthApplications pe User. Pagină UI expune detaliile în HTML.
"""
import subprocess, re, json

# 1. Get gh token
token_proc = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
token = token_proc.stdout.strip()
print(f"gh token: {len(token)} chars, prefix: {token[:8]}...")

# 2. Check gh auth status
status_proc = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
print(f"gh auth status: {status_proc.stderr.strip()[:200]}")

import requests

# 3. Try direct HTTP la pagina app settings cu gh token ca Authorization
print("\n3. Acces HTTP GET https://github.com/settings/applications/3818773 ...")
headers = {
    "Authorization": f"token {token}",
    "Accept": "text/html,application/xhtml+xml,application/json",
    "User-Agent": "Mozilla/5.0",
}

r = requests.get("https://github.com/settings/applications/3818773", headers=headers, timeout=20, allow_redirects=True)
print(f"   HTTP: {r.status_code}")
print(f"   Final URL: {r.url}")

if r.status_code == 200:
    html = r.text
    # Căutăm client_id în HTML (format Iv1.xxxxxxxxxxxxxxxxxxxx sau ghs_ sau numeric)
    # GitHub expune client_id ca: data-client-id="Iv1..." sau în JSON în script tags
    patterns = [
        (r'client[_-]?id["\']?\s*[:=]\s*["\'](Iv1\.[A-Za-z0-9]+)', "client_id Iv1"),
        (r'client_id["\']?\s*:\s*["\']([0-9]+)', "client_id numeric"),
        (r'application-client-id["\']?\s*content=["\'](Iv1\.[A-Za-z0-9]+)', "meta tag"),
        (r'data-client-id=["\'](Iv1\.[A-Za-z0-9]+)', "data-client-id attr"),
        (r'clientId["\']?\s*:\s*["\']([A-Za-z0-9_.-]+)', "clientId JSON"),
    ]
    
    found = False
    for pat, desc in patterns:
        m = re.search(pat, html, re.IGNORECASE)
        if m:
            print(f"   ✅ {desc}: {m.group(1)}")
            found = True
    
    if not found:
        # Căutăm orice referință la 3818773 în HTML
        if "3818773" in html:
            print("   '3818773' apare în HTML — pagina conține app-ul")
        # Print fragment conținut
        idx = html.lower().find("client")
        if idx >= 0:
            print(f"   HTML fragment ('client' @ {idx}): {html[idx-50:idx+200][:200]}")
        idx2 = html.lower().find("application")
        if idx2 >= 0:
            print(f"   HTML fragment ('application' @ {idx2}): {html[idx2-50:idx2+200][:200]}")
        print(f"   HTML total length: {len(html)}")
        print(f"   First 500 chars: {html[:500]}")
else:
    print(f"   ❌ HTTP {r.status_code} — conținut: {r.text[:200]}")
    print(f"   (dacă conține 'login' sau 'sign in', userul trebuie să fie autentificat în browser)")
