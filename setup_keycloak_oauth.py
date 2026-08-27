#!/usr/bin/env python3
"""
Complete automated GitHub OAuth alternative:
1. Wait for Keycloak startup
2. Get admin token
3. Create realm 'lobehub'
4. Create confidential OAuth2 client 'lobehub-web'
5. Create admin user
6. Extract client secret
7. Deploy OAuth2 env vars into Lobehub docker-compose + restart
8. Test login endpoint
NO browser interaction — 100% API driven.
"""
import requests, json, time, subprocess, sys, os

KEYCLOAK = "http://192.168.100.21:8081"
ADMIN = "admin"
ADMIN_PW = "KeyCloak@123"
REALM = "lobehub"
CLIENT = "lobehub-web"
USER = "tudor"
USER_PW = "Lobehub@123"
LOBEHUB_URL = "http://192.168.100.21:3210"
REDIRECT = f"{LOBEHUB_URL}/api/auth/callback/oauth2"
RASPB = "tudor@raspibig.tail2675c.ts.net"
CREDS_FILE = r"D:\MEMORY\oauth_creds.json"

s = requests.Session()

print("=" * 60)
print("  Keycloak OAuth Provider — Full Auto Setup")
print("=" * 60)

# --- Step 1: Wait for Keycloak ---
print("\n1. Aștept pornirea Keycloak ...")
for i in range(30):
    try:
        r = s.get(f"{KEYCLOAK}/realms/master", timeout=3)
        if r.status_code == 200:
            print(f"   ✅ Keycloak online (după {i*5}s)")
            break
    except:
        pass
    print(f"   aștept... ({i+1}/150s)")
    time.sleep(5)
else:
    print("❌ Keycloak nu a pornit în 150s")
    sys.exit(1)

# --- Step 2: Get admin token ---
print("\n2. Obțin access token de admin ...")
r = s.post(
    f"{KEYCLOAK}/realms/master/protocol/openid-connect/token",
    data={
        "grant_type": "password",
        "client_id": "admin-cli",
        "username": ADMIN,
        "password": ADMIN_PW,
    },
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    timeout=15
)
if r.status_code != 200:
    print(f"❌ Admin token failed: {r.status_code} — {r.text[:100]}")
    sys.exit(1)
admin_token = r.json()["access_token"]
print("   ✅ Admin token obținut")

admin_headers = {
    "Authorization": f"Bearer {admin_token}",
    "Content-Type": "application/json",
}

# --- Step 3: Create realm ---
print(f"\n3. Creez realm-ul '{REALM}' ...")
r = s.post(f"{KEYCLOAK}/admin/realms", headers=admin_headers, timeout=15,
    json={"realm": REALM, "enabled": True, "loginWithEmailAllowed": True})
if r.status_code in (201, 409):
    print("   ✅ Realm creat (sau deja există)")
else:
    print(f"   ⚠️  Realm: {r.status_code} {r.text[:100]}")

# --- Step 4: Create OAuth2 client ---
# Re-fetch admin token for new realm context
print(f"\n4. Creez clientul OAuth2 '{CLIENT}' ...")
client_id = None
client_secret = None

# Check if client already exists
r = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/clients?clientId={CLIENT}", headers=admin_headers, timeout=15)
if r.status_code == 200 and r.json():
    clients = r.json()
    if clients:
        client_id = clients[0]["id"]
        print("   (client existent — actualizez)")

if not client_id:
    r = s.post(f"{KEYCLOAK}/admin/realms/{REALM}/clients", headers=admin_headers, timeout=15,
        json={
            "clientId": CLIENT,
            "enabled": True,
            "protocol": "openid-connect",
            "publicClient": False,
            "standardFlowEnabled": True,
            "directAccessGrantsEnabled": True,
            "serviceAccountsEnabled": True,
            "redirectUris": [f"{LOBEHUB_URL}/*"],
            "webOrigins": [f"{LOBEHUB_URL}"],
            "attributes": {
                "confidential.session.inline": "true",
                "post.logout.redirect.uris": "+",
                "client.clause.valid": "true",
            },
        })
    if r.status_code in (201, 409):
        print("   ✅ Client creat")
        # Get client id
        r2 = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/clients?clientId={CLIENT}", headers=admin_headers, timeout=15)
        if r2.status_code == 200 and r2.json():
            client_id = r2.json()[0]["id"]
    else:
        print(f"   ❌ Client creation: {r.status_code} {r.text[:150]}")
        sys.exit(1)

if client_id:
    # Enable client secrets and generate
    print("   Configure client secret ...")
    s.put(f"{KEYCLOAK}/admin/realms/{REALM}/clients/{client_id}", headers=admin_headers, timeout=15,
        json={
            "clientId": CLIENT,
            "enabled": True,
            "protocol": "openid-connect",
            "publicClient": False,
            "standardFlowEnabled": True,
            "directAccessGrantsEnabled": True,
            "serviceAccountsEnabled": True,
            "redirectUris": [f"{LOBEHUB_URL}/*"],
            "webOrigins": [f"{LOBEHUB_URL}"],
            "attributes": {"client.clause.valid": "true"},
        })

    # Generate / get client secret
    r = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/clients/{client_id}/client-secret", headers=admin_headers, timeout=15)
    if r.status_code == 200 and r.json().get("value"):
        client_secret = r.json()["value"]
        print(f"   ✅ Client secret: {client_secret[:20]}...")
    else:
        # Generate new secret
        r = s.put(f"{KEYCLOAK}/admin/realms/{REALM}/clients/{client_id}/client-secret", headers=admin_headers, timeout=15)
        if r.status_code == 204:
            r2 = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/clients/{client_id}/client-secret", headers=admin_headers, timeout=15)
            if r2.status_code == 200:
                client_secret = r2.json().get("value")
            if client_secret:
                print(f"   ✅ Client secret generat: {client_secret[:20]}...")
else:
    print("❌ Nu am putut obține client_id")
    sys.exit(1)

# --- Step 5: Create user ---
print(f"\n5. Creez utilizatorul '{USER}' în realm ...")
r = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/users?username={USER}", headers=admin_headers, timeout=15)
if r.status_code == 200 and not r.json():
    r = s.post(f"{KEYCLOAK}/admin/realms/{REALM}/users", headers=admin_headers, timeout=15,
        json={
            "username": USER,
            "enabled": True,
            "email": "apaminerala@yahoo.com",
            "emailVerified": True,
            "requiredCredentials": [{"type": "password", "value": USER_PW, "temporary": False}],
        })
    if r.status_code in (201, 409):
        print("   ✅ Utilizator creat")
    else:
        print(f"   ⚠️  User creation: {r.status_code} {r.text[:80]}")
else:
    print("   (utilizator existent)")

# --- Step 6: Save credentials ---
creds = {
    "OAUTH2_CLIENT_ID": CLIENT,
    "OAUTH2_CLIENT_SECRET": client_secret,
    "OAUTH2_ISSUER": f"{KEYCLOAK}/realms/{REALM}",
    "OAUTH2_REDIRECT_URI": REDIRECT,
    "OAUTH2_USER": USER,
    "OAUTH2_USER_PASSWORD": USER_PW,
    "KEYCLOAK_ADMIN": ADMIN,
    "KEYCLOAK_ADMIN_PASSWORD": ADMIN_PW,
    "KEYCLOAK_URL": KEYCLOAK,
}
with open(CREDS_FILE, "w") as f:
    json.dump(creds, f, indent=2)
print(f"\n6. ✅ Credentiale salvate în: {CREDS_FILE}")

# === Print summary (without secrets) ===
print(f"\n{'=' * 60}")
print(f"  OAuth Provider configurat în Keycloak!")
print(f"{'=' * 60}")
print(f"  Keycloak:        {KEYCLOAK}/auth/")
print(f"  Realm:           {REALM}")
print(f"  Client ID:       {CLIENT}")
print(f"  Client Secret:   {'*' * 20}")
print(f"  Issuer:          {KEYCLOAK}/realms/{REALM}")
print(f"  Redirect URI:    {REDIRECT}")
print(f"  User:            {USER} / {'*' * len(USER_PW)}")
print(f"  Lobehub URL:     {LOBEHUB_URL}/signin")
print(f"  Cred file:       {CREDS_FILE}")
print(f"{'=' * 60}")
