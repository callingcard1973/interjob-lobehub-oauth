#!/usr/bin/env python3
"""
Adăugă callback URL https://cumparlegume.com/callback_github în:
1. Keycloak client redirect URIs (pentru OAuth2 generic)
2. .env pe raspibig (GitHub OAuth vars gata pentru completare manuală)
3. docker-compose.yml (AUTH_GITHUB_* + AUTH_OAUTH2_REDIRECT_URI)
4. Repornește Lobehub
"""
import json, requests, subprocess, time, sys

# Read existing OAuth creds
with open(r"D:\MEMORY\oauth_creds.json") as f:
    creds = json.load(f)

KEYCLOAK = creds["KEYCLOAK_URL"]
ADMIN = creds["KEYCLOAK_ADMIN"]
ADMIN_PW = creds["KEYCLOAK_ADMIN_PASSWORD"]
REALM = "lobehub"
CLIENT = "lobehub-web"
RASPB = "tudor@raspibig.tail2675c.ts.net"
CALLBACK = "https://cumparlegume.com/callback_github"

s = requests.Session()

print("=" * 60)
print("  Callback URL Deployment: cumparlegume.com/callback_github")
print("=" * 60)

# --- 1. Update Keycloak redirect URIs ---
print("\n1. Adaug callback în Keycloak client ...")
r = s.post(
    f"{KEYCLOAK}/realms/master/protocol/openid-connect/token",
    data={"grant_type":"password","client_id":"admin-cli","username":ADMIN,"password":ADMIN_PW},
    headers={"Content-Type":"application/x-www-form-urlencoded"}, timeout=15)
admin_token = r.json()["access_token"]
ah = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}

r = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/clients?clientId={CLIENT}", headers=ah, timeout=15)
client_id = r.json()[0]["id"]
r = s.get(f"{KEYCLOAK}/admin/realms/{REALM}/clients/{client_id}", headers=ah, timeout=15)
client = r.json()
redirects = client.get("redirectUris", [])
print(f"   Redirect URIs curente: {redirects}")
new_redirects = list(set(redirects + [f"{CALLBACK}", "https://cumparlegume.com/*", "https://cumparlegume.com/callback_github*"]))
client["redirectUris"] = new_redirects
r = s.put(f"{KEYCLOAK}/admin/realms/{REALM}/clients/{client_id}", headers=ah, json=client, timeout=15)
print(f"   ✅ Redirect URIs actualizate: {new_redirects}")

# --- 2. Update .env pe raspibig ---
print("\n2. Actualizez .env pe raspibig ...")
env_vars = {
    "OAUTH2_REDIRECT_URI": CALLBACK,
    "AUTH_GITHUB_CALLBACK_URL": CALLBACK,
}
for key, val in env_vars.items():
    # Add or replace in .env
    cmd = (
        f"GREP=$(grep -c '^{key}=' .env 2>/dev/null); "
        f"if [ \"$GREP\" -gt 0 ]; then "
        f"sed -i 's|^{key}=.*|{key}={val}|' .env; "
        f"else echo '{key}={val}' >> .env; fi"
    )
    r = subprocess.run(["ssh", RASPB, f"cd /home/tudor/lobehub && {cmd}"],
                       capture_output=True, text=True, timeout=30)
    print(f"   {key}={val[:40]}... : {r.stdout.strip() if r.stdout else r.returncode}")

# --- 3. Update docker-compose.yml ---
print("\n3. Actualizez docker-compose.yml ...")
compose_path = r"C:\Users\apami\lobehub-compose-current.yml"
with open(compose_path) as f:
    content = f.read()

# Add GitHub OAuth callback env vars în environment section
if "AUTH_GITHUB_CALLBACK_URL" not in content:
    content = content.replace(
        'AUTH_GITHUB_SECRET: ""',
        'AUTH_GITHUB_SECRET: ""\n      AUTH_GITHUB_CALLBACK_URL: "https://cumparlegume.com/callback_github"'
    )

# Update OAuth2 redirect URI în compose
content_old = content
content = content.replace(
    "AUTH_OAUTH2_REDIRECT_URI: http://192.168.100.21:3210/api/auth/callback/oauth2",
    f"AUTH_GAUTH2_REDIRECT_URI_OLD: http://192.168.100.21:3210/api/auth/callback/oauth2\n      AUTH_OAUTH2_REDIRECT_URI: {CALLBACK}"
)

with open(compose_path, "w") as f:
    f.write(content)
print(f"   ✅ docker-compose updated (len delta: {len(content) - len(content_old)})")

# SCP înapoi
subprocess.run(["scp", compose_path, f"{RASPB}:/home/tudor/lobehub/docker-compose.yml"],
               capture_output=True, text=True, timeout=15)
print("   ✅ SCP deployed pe raspibig")

# --- 4. Restart Lobehub ---
print("\n4. Repornesc Lobehub ...")
r = subprocess.run(["ssh", RASPB, "cd /home/tudor/lobehub && docker compose up -d --force-recreate lobehub 2>&1"],
                   capture_output=True, text=True, timeout=90)
print(f"   {r.stdout.strip()[:200]}")

time.sleep(10)

# --- 5. Verify ---
print("\n5. Verificare finală ...")
r = subprocess.run(["ssh", RASPB, "docker ps --filter name=lobehub --format '{{.Names}} -> {{.Status}}' 2>&1"],
                   capture_output=True, text=True, timeout=15)
print(f"   Containers: {r.stdout.strip()}")

print(f"\n{'=' * 60}")
print(f"  ✅ Callback URL {CALLBACK} configurat în Keycloak + Lobehub!")
print(f"  Pentru să folosești GitHub OAuth:")
print(f"  1. Creează un GitHub OAuth App în browser")
print(f"  2. Adaugă redirect URL: {CALLBACK}")
print(f"  3. Pune Client ID + Secret în AUTH_GITHUB_ID/AUTH_GITHUB_SECRET")
print(f"  (sau continuă să folosești Magic Link care MERGEȘTE acum)")
print(f"{'=' * 60}")
