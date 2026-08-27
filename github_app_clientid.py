#!/usr/bin/env python3
"""
Extrage GitHub OAuth App Client ID prin GitHub GraphQL API.
GraphQL query viewer.oauthApplications expune clientId pentru fiecare app.
GitHub REST API folosește slug (nu numeric ID), deci 3818773 da 404 în REST.
GraphQL are field `databaseId` (numeric) + `clientId` (string).
"""
import subprocess, json

query = """
{
  viewer {
    oauthApplications(first: 20) {
      nodes {
        name
        databaseId
        clientId
        url
      }
    }
  }
}
"""

print("Querying GitHub GraphQL API pentru OAuth apps ...")
r = subprocess.run(
    ["gh", "api", "graphql", "-f", f"query={query}"],
    capture_output=True, text=True, timeout=20
)

if r.returncode != 0:
    print(f"❌ gh api graphql failed: {r.stderr[:200]}")
    print("Trying with --hostname github.com ...")
    r = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "graphql", "-f", f"query={query}"],
        capture_output=True, text=True, timeout=20
    )

print(f"\nResponse: {r.stdout[:600] if r.stdout else r.stderr[:300]}")

try:
    d = json.loads(r.stdout)
    apps = d.get("data", {}).get("viewer", {}).get("oauthApplications", {}).get("nodes", [])
    print(f"\n✅ Found {len(apps)} OAuth app(s) owned by authenticated user:")
    match = None
    for a in apps:
        dbid = a.get("databaseId")
        cid = a.get("clientId")
        name = a.get("name")
        url = a.get("url")
        print(f"  ─ databaseId={dbid}  clientId={cid}  name={name}")
        if str(dbid) == "3818773":
            match = a

    if match:
        client_id = match["clientId"]
        print(f"\n>>> 🎉 MATCH: GitHub OAuth App #{3818773}!")
        print(f"    Client ID = {client_id}")
        print(f"    Name      = {match['name']}")
        print(f"    URL       = {match.get('url')}")
        # Save for config
        with open("github_app_client_id.json", "w") as f:
            json.dump({
                "app_database_id": 3818773,
                "client_id": client_id,
                "name": match["name"],
                "url": match.get("url"),
                "note": "GitHub GraphQL API — clientId found. Secret STILL needs manual generation in browser."
            }, f, indent=2)
        print(f"    Saved to github_app_client_id.json")
        print(f"\n    NEXT STEP: Generate a Client Secret în browser la")
        print(f"    https://github.com/settings/applications/3818773")
        print(f"    → click 'Generate a new client secret' → copy → pastă aici")
    else:
        print(f"\n⚠️  App #3818773 NOT found în lista userului.")
        print(f"    Poate că app-ul este într-un organization, sau 3818773 e un alt tip de ID.")
except json.JSONDecodeError as e:
    print(f"\n❌ JSON parse error: {e}")
    print(f"   Raw stdout: {r.stdout[:400]}")
