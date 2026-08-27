#!/usr/bin/env python3
"""
GitHub OAuth App Client Secret Generator în browser prin Playwright.
Deschide Chrome cu profilul utilizatorului (dacă e logat în GitHub) și:
1. Accesează https://github.com/settings/applications/3818773
2. Click "Generate a new client secret" → confirm
3. Click "Copy" → extrage secret din clipboard
4. Salvează în .env pentru Lobehub
Dacă contul are Google SSO și userul NU e logat în Google → browser-ul e deschis
pentru să se logheze manual (playwright face wait_for_selector).
"""
import subprocess, os, time, sys, re

from playwright.sync_api import sync_playwright

CHROME_PROFILE = r"C:\Users\apami\AppData\Local\Google\Chrome\User Data\Default"
APP_URL = "https://github.com/settings/applications/3818773"
ENV_OUTPUT = r"D:\MEMORY\oauth_github_creds.json"

def get_clipboard():
    try:
        r = subprocess.run(["powershell", "-Command", "Get-Clipboard"],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip()
    except:
        return ""

def main():
    with sync_playwright() as p:
        print("Launching Chrome (headful, cu profil utilizator)...")
        context = p.chromium.launch_persistent_context(
            user_data_dir=CHROME_PROFILE,
            headless=False,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        page = context.new_page()
        page.set_viewport_size({"width": 1600, "height": 1000})

        print(f"Navigating to {APP_URL} ...")
        page.goto(APP_URL, wait_until="domcontentloaded", timeout=60000)
        time.sleep(2)

        # Check dacă e logat în GitHub
        if page.url.startswith("https://github.com/login"):
            print("⚠️  Userul NU e logat în GitHub în Chrome — browser deschis pentru login manual")
            print("    (contul are Google SSO — te loghează în Google apoi GitHub")
            print("    Apoi apasă ENTER în consolă când ești logat în GitHub)")
            try:
                page.wait_for_url("https://github.com/settings/applications/*", timeout=180000)
                print("✅ Logat în GitHub — continui cu generarea secretului")
            except Exception:
                print("TIMEOUT așteptare login — nu s-a logat în 3 minute")
                context.close()
                # Try to read clipboard anyway (user might have copied manually)
                cb = get_clipboard()
                if cb and re.match(r'gh[po]_[A-Za-z0-9]{20,}', cb):
                    print("✅ Clipboard conține un secret:", cb[:15] + "..." + cb[-5:])
                    _save_secret(cb)
                    return
                sys.exit(1)
        else:
            print("✅ Already logged in în GitHub")

        # Look for "Generate a new client secret" button
        print("Căut generate client secret button ...")
        generate_found = False
        # Try multiple selector strategies
        selectors = [
            "text=Generate a new client secret",
            "button[name='button'][value='generate_secret']",
            "button[data-details-container-group='true']:has-text('Generate')",
            "button[type='submit']:has-text('Generate')",
        ]
        for sel in selectors:
            try:
                locator = page.locator(sel)
                if locator.count() > 0 and locator.is_visible():
                    locator.scroll_into_view_if_needed()
                    locator.click(force=True, timeout=10000)
                    generate_found = True
                    print(f"✅ Clicked: {sel}")
                    break
            except Exception:
                continue

        if not generate_found:
            # Maybe secret already exists — look for existing secret button
            text = page.content()
            if "Client secret" in text and ("•••••" in text or "gh" in text[:5000]):
                print("🔐 Secret deja existent — încerc să-l copiez din UI")
            else:
                print("❌ Nu am găsi butonul de generare a secretului în pagină")
                print("   Te rog: generează manual în browser și dă-mi secretul")
                cb = get_clipboard()
                print("Clipboard now:", cb[:10] + "..." if cb else "(gol)")
                context.close()
                sys.exit(1)

        time.sleep(1)

        # Confirm modal
        print("Confirm modal (dacă există) ...")
        try:
            page.get_by_role("button", name="Generate secret").click(timeout=5000)
            time.sleep(1)
        except Exception:
            print("(fără confirm modal — secret generat direct)")

        # Wait for new secret să apara și click "Copy"
        print("Căut butonul 'Copy' pentru secret ...")
        time.sleep(3)
        copy_found = False
        copy_selectors = ["text=Copy", "button:has-text('Copy')", "button[type='submit']:has-text('Copy')"]
        for sel in copy_selectors:
            try:
                loc = page.locator(sel)
                if loc.count() > 0 and loc.is_visible():
                    loc.click(timeout=5000)
                    copy_found = True
                    print(f"✅ Clicked Copy: {sel}")
                    break
            except Exception:
                continue

        time.sleep(1)

        # Read clipboard
        secret = get_clipboard()
        secret = secret.strip()
        # GitHub secret format: ghs_ / gho_ + 36+ char
        clean = re.search(r'gh[sopu]_[A-Za-z0-9]{36,}', secret)
        if clean:
            secret = clean.group(0)
        elif secret and re.match(r'gh[sopu]_[A-Za-z0-9]{36,}', secret):
            secret = secret
        else:
            # Try to read secret din modal (fallback)
            print("Clipboard nu are secret clon — încerc să citesc din modal ...")
            try:
                # Secret code element
                code_text = page.text_content("code, .secret-code, pre, code[class*='secret']")
                if code_text and re.search(r'gh[sopu]_[A-Za-z0-9]{36,}', code_text):
                    secret = re.search(r'gh[sopu]_[A-Za-z0-9]{36,}', code_text).group(0)
            except Exception:
                pass

        context.close()

        if secret and (secret.startswith("gh") or len(secret) >= 20):
            print(f"\n🎉 SECRET EXTRAS: {secret[:15]}...{secret[-5:]}")
            _save_secret(secret)
        else:
            print("\n❌ Nu am putut extrage secretul din clipboard")
            print("   Te rog să-l dai manual — sunt în browser, ai Generat un secret recent")
            print("   Clipboard curent:", repr(secret[:30] if secret else "EMPTY"))

def _save_secret(secret):
    import json
    data = {"github_client_secret": secret}
    # Read existing if any
    if os.path.exists(ENV_OUTPUT):
        try:
            with open(ENV_OUTPUT) as f:
                data = json.load(f) | data
        except:
            pass
    # Try to get client_id from page
    with open(ENV_OUTPUT, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Salvat în {ENV_OUTPUT}")

if __name__ == "__main__":
    main()
