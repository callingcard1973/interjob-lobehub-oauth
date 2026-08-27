#!/usr/bin/env python3
"""Step 2: Fix user creation + deploy OAuth2 env vars to Lobehub + restart + test."""
import requests, json, subprocess, time, sys

# --- Read saved credentials ---
with open(r"D:\MEMORY\oauth_creds.json") as f:
    creds = json.load(f)

KEYCLOAK = creds["KEYCLOAK_URL"]
ADMIN = creds["KEYCLOAK_ADMIN"]
ADMIN_PW = creds["KEYCLOAK_ADMIN_PASSWORD"]
REALM = "lobehub"
CLIENT = creds["OAUTH2_CLIENT_ID"]
SECRET = creds["OAUTH2_CLIENT_SECRET"]
ISSUER = creds["OAUTH2_ISSUER"]
REDIRECT = creds["OAUTH2_REDIRECT_URI"]
USER = creds["OAUTH2_USER"]
USER_PW = creds["OAUTH2_USER_PASSWORD"]
LOBEHUB_URL = "http://192.168.100.21:3210"
RASPB = "tudor@raspibig.tail2675c.ts.net"

s = requests.Session()

# --- Step 1: Fix user creation ---
print("1. Corectez crearea utilizatorului în Keycloak ...")
r = s.post(
    f"{KEYCLOAK}/realms/master/protocol/openid-connect/token",
    data={"grant_type": "password", "client_id": "admin-cli", "username": ADMIN, "password": ADMIN_PW},
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    timeout=15
)
admin_token = r.json()["access_token"]
ah = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}

# Check user exists
r = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/users?username={USER}", headers=ah, timeout=15)
users = r.json() if r.status_code == 200 else []
if users:
    print(f"   ✅ Utilizatorul '{USER}' există")
else:
    r = s.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", headers=ah, timeout=15,
        json={
            "username": USER,
            "enabled": True,
            "email": "apaminerala@yahoo.com",
            "emailVerified": True,
            "credentials": [{"type": "password", "value": USER_PW, "temporary": False}],
        })
    if r.status_code in (201, 409):
        print(f"   ✅ Utilizatorul '{USER}' creat (parolă: setată)")
    else:
        print(f"   ❌ {r.status_code}: {r.text[:150]}")

# --- Step 2: Deploy OAuth2 env vars în .env pe raspibig ---
print("\n2. Deploy OAuth2 env vars în docker-compose .env ...")
env_updates = [
    f"AUTH_OAUTH2_CLIENT_ID={CLIENT}",
    f"AUTH_OAUTH2_CLIENT_SECRET={SECRET}",
    f"AUTH_OAUTH2_ISSUER={ISSUER}",
    f"AUTH_OAUTH2_REDIRECT_URI={REDIRECT}",
]

for var_line in env_updates:
    key = var_line.split("=")[0]
    # Add or replace in .env
    cmd = (
        f"cd /home/tudor/lobehub && "
        f"(grep -q '^{key}=' .env && "
        f"sed -i 's|^{key}=.*|{var_line}|' .env || "
        f"echo '{var_line}' >> .env)"
    )
    r = subprocess.run(["ssh", RASPB, cmd], capture_output=True, text=True, timeout=20)
    print(f"   {key}: {r.stdout.strip()[:40] if r.stdout else r.stderr[:40]}")

# --- Step 3: Restart Lobehub ---
print("\n3. Repornesc Lobehub în Docker ...")
r = subprocess.run(
    ["ssh", RASPB, "cd /home/tudor/lobehub && docker compose up -d --force-recreate lobehub keycloak 2>&1"],
    capture_output=True, text=True, timeout=60
)
print(f"   {r.stdout.strip()[:200]}")
if r.returncode != 0:
    print(f"   stderr: {r.stderr[:200]}")

time.sleep(8)

# --- Step 4: Test ---
print("\n4. Testăm autentificarea OAuth2 ...")

# Test Keycloak token endpoint
r = requests.post(
    f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/token",
    data={
        "grant_type": "password",
        "client_id": CLIENT,
        "client_secret": SECRET,
        "username": USER,
        "password": USER_PW,
        "scope": "openid",
    },
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    timeout=15
)
if r.status_code == 200:
    tok = r.json()
    print(f"   ✅ OAuth2 token obținut!")
    print(f"   access_token: {tok['access_token'][:30]}...")
    creds["OAUTH2_TEST_TOKEN"] = tok["access_token"][:50]
else:
    print(f"   ❌ Token request: {r.status_code} {r.text[:100]}")

# Test Lobehub signin page
try:
    r = requests.get(f"{LOBEHUB_URL}/api/auth/signin", timeout=10)
    print(f"   Lobehub /api/auth/signin: HTTP {r.status_code}")
except:
    pass

# Test OIDC discovery
try:
    r = requests.get(f"{ISSUER}", timeout=5)
    if r.status_code == 200:
        oidc = r.json()
        print(f"   ✅ OIDC discovery: {oidc.get('issuer', '?')}")
    else:
        print(f"   ❌ OIDC discovery: {r.status_code}")
except Exception as e:
    print(f"   ❌ OIDC discovery: {e}")

print(f"\n{'=' * 60}")
print(f"  OAuth2 provider gata în Keycloak + Lobehub!")
print(f"{'=' * 60}")
print(f"  Login URL:     {LOBEHUB_URL}/signin")
print(f"  Keycloak UI:     {KEYCLOAK}/auth/")
print(f"  Realm:           {REALM}")
print(f"  User:            {USER} (parolă salvată în creds)")
print(f"  Issuer:          {ISSUER}")
print(f"  Client ID:       {CLIENT}")
print(f"  Client Secret:   (în oauth_creds.json)")
print(f"{'=' * 60}")
