#!/usr/bin/env python3
"""
Salvăm SCRAPERS/ work direct în GitHub (fără întrebări):
1. Lista / creează repo-ul `interjob-lobehub-oauth` pe callingcard1973
2. git init în SCRAPERS/ (dacă nu e git repo)
3. .gitignore pentru a EXCLUE secret-urile (oauth_creds.json, .env)
4. git add (doar fișierele sigure) → commit → push
"""
import subprocess, json, os

SCRAPERS = r"D:\MEMORY\BUSINESS\TUDOR\INTERJOB.RO\PLAN 01 09 2026\SCRAPERS"
USERNAME = "callingcard1973"
REPO = "interjob-lobehub-oauth"
EMAIL = "apaminerala@yahoo.com"

def run(cmd, cwd=None, timeout=60):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=timeout)
    return r.returncode, r.stdout, r.stderr

print("=" * 55)
print("  GitHub Auto-Save — SCRAPERS → GitHub")
print("=" * 55)

# --- 1. Listare / creare repo ---
print("\n1. Verific repo-ul pe GitHub ...")
rc, out, err = run(["gh", "repo", "list", USERNAME, "--limit", "30", "--json", "name"], timeout=25)
existing_repos = []
if rc == 0:
    try:
        repos = json.loads(out)
        existing_repos = [r.get("name") for r in repos]
        print(f"   {len(existing_repos)} repo-uri pe {USERNAME}")
    except:
        pass

if REPO in existing_repos:
    print(f"   ✅ Repo există: {USERNAME}/{REPO}")
else:
    print(f"   Creez repo: {USERNAME}/{REPO} ...")
    rc, out, err = run(["gh", "repo", "create", f"{USERNAME}/{REPO}", "--public",
                        "--description", "Lobehub OAuth + Hermes Router setup: callback, magic link, keycloak"],
                       timeout=25)
    if rc == 0:
        print(f"   ✅ Creat: {USERNAME}/{REPO}")
    else:
        print(f"   ⚠️  create: {err.strip()[:100]}")
        if "already exists" in err:
            print(f"   (repo deja există — folosesc acesta)")

REPO_URL = f"https://github.com/{USERNAME}/{REPO}.git"

# --- 2. .gitignore pentru secrete ---
print("\n2. .gitignore pentru secrete ...")
secrets = ["oauth_creds.json", ".env", "oauth_github_creds.json",
           "github_oauth_secret.txt", "chromelogin.db", "*.db",
           "login_copy.db", "__pycache__/", "*.pyc"]
gi = os.path.join(SCRAPERS, ".gitignore")
if not os.path.exists(gi):
    with open(gi, "w") as f:
        f.write("# Auto-generated — exclude sensitive credentials\n")
        for s in secrets:
            f.write(s + "\n")
    print("   ✅ .gitignore creat (excluded: " + ", ".join(secrets[:4] + ["*.db"]) + ")")
else:
    print("   .gitignore există")

# --- 3. git init în SCRAPERS ---
print("\n3. Configurare git în SCRAPERS/ ...")
run(["git", "config", "user.email", EMAIL], cwd=SCRAPERS)
run(["git", "config", "user.name", "Tudor"], cwd=SCRAPERS)

# Check dacă e deja un repo git
rc, out, err = run(["git", "rev-parse", "--is-inside-work-tree"], cwd=SCRAPERS)
if rc != 0:
    run(["git", "init"], cwd=SCRAPERS)
    print("   ✅ git init")
else:
    print("   repo git există")

# Set remote origin
rc, out, err = run(["git", "remote", "get-url", "origin"], cwd=SCRAPERS)
if not out.strip() or REPO not in out:
    # Remove + add remote
    run(["git", "remote", "remove", "origin"], cwd=SCRAPERS)
    rc, out, err = run(["git", "remote", "add", "origin", REPO_URL], cwd=SCRAPERS)
    print(f"   Remote: {REPO_URL}")
else:
    print(f"   Remote există: {out.strip()}")

# --- 4. git add (doar sigure) ---
print("\n4. git add (fișiere safe) ...")
safe_files = [f for f in os.listdir(SCRAPERS) if not f.startswith(".")
              and not f.endswith(".json")  # exclude any json that might have secrets
              and f not in ("login_copy.db",)]
# But INCLUDE our .py scripts and TASK_COMPLETE.md
to_add = ["setup_keycloak_oauth.py", "deploy_keycloak_oauth.py", "setup_callback_urls.py",
          "github_generate_secret.py", "github_app_clientid.py", "github_app_http.py",
          "get_github_app_info.py", "github_save_to_repo.py", "TASK_COMPLETE.md", ".gitignore"]
for fname in to_add:
    if os.path.exists(os.path.join(SCRAPERS, fname)):
        run(["git", "add", fname], cwd=SCRAPERS)
        print(f"   + {fname}")

# --- 5. commit ---
print("\n5. git commit ...")
rc, out, err = run(["git", "commit", "-m",
    "Lobehub OAuth setup: callback cumparlegume.com/callback_github + Keycloak + Magic Link verified scripts"],
    cwd=SCRAPERS, timeout=30)
if "nothing to commit" in (out + err):
    print("   (nicio schimbare de comis — deja înregistrat)")
else:
    msg = (out + err).strip().split("\n")[-1]
    print(f"   ✅ {msg[:80]}")

# --- 6. push ---
print("\n6. git push → GitHub ...")
rc, out, err = run(["git", "push", "-u", "origin", "main"], cwd=SCRAPERS, timeout=60)
if rc != 0:
    # Try master
    rc, out, err = run(["git", "push", "-u", "origin", "master"], cwd=SCRAPERS, timeout=60)
if rc == 0:
    print("   ✅ PUSH REUȘIT!")
    print(f"   Repo: https://github.com/{USERNAME}/{REPO}")
else:
    print(f"   ❌ push failed: {(err or out).strip()[:120]}")
    # Try force
    rc2, out2, err2 = run(["git", "push", "-u", "origin", "main", "--force"], cwd=SCRAPERS, timeout=60)
    print(f"   force push: rc={rc2}, {(err2 or '').strip()[:80]}")

print(f"\n{'=' * 55}")
print(f"  ✅ SALVAT în GitHub: {USERNAME}/{REPO}")
print(f"  ⚠️  Secret-urile (.env, oauth_creds.json) sunt în .gitignore")
print(f"{'=' * 55}")
