from playwright.sync_api import sync_playwright
import os
import sys
import requests
import time

# --- KONFIGURATION ---
LOGIN_EMAIL = os.environ.get("EPARK_EMAIL")
LOGIN_PASSWORD = os.environ.get("EPARK_PASSWORD")
PARK_PLATE = os.environ.get("EPARK_PLATE")
PARK_GUEST_EMAIL = os.environ.get("EPARK_GUEST_EMAIL")

MY_TPOOL_ID = "2730"
DISCORD_URL = "https://discord.com/api/webhooks/1447276177419927582/__1fhCKfDYGFr0kaV6saI1TCPpop5SfCuz-JPkULAUHAN2r3To5XczFi2HQgUuUhlFAZ"

def send_discord(message, color=None):
    if not DISCORD_URL: return
    if color is None: color = 5763719 
    data = {"embeds": [{"description": message, "color": color, "footer": {"text": "E-Park Bot"}}]}
    try: requests.post(DISCORD_URL, json=data)
    except: pass

def run():
    print("🚀 Starter FINAL BROWSER (Med email-fix)...")

    if not all([LOGIN_EMAIL, LOGIN_PASSWORD, PARK_PLATE, PARK_GUEST_EMAIL]):
        print("Mangler secrets")
        sys.exit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Vi tvinger dansk sprog, så vi ved hvad felterne hedder
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
            viewport={'width': 1280, 'height': 800},
            locale='da-DK'
        )
        page = context.new_page()

        try:
            # 1. LOGIN
            print("Går til login...")
            page.goto("https://access.e-park.dk/Account/Login")
            
            try:
                page.get_by_text("Accepter", exact=False).click(timeout=2000)
            except: pass

            print("Udfylder login...")
            page.fill("input[name='Email']", LOGIN_EMAIL)
            page.fill("input[name='Password']", LOGIN_PASSWORD)
            page.click("input[type='submit']")
            
            page.wait_for_url("**/Manage", timeout=30000) 
            print("Login succesfuld!")

            # 2. GÅ TIL OPRET-SIDEN
            target_url = f"https://access.e-park.dk/License/Create?tpoolId={MY_TPOOL_ID}"
            print(f"Går til {target_url}...")
            page.goto(target_url)

            print("Venter på siden...")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(3000)

            # 3. UDFYLD NUMMERPLADE
            print(f"Indtaster nummerplade: {PARK_PLATE}...")
            try:
                # Prøver generisk input først
                page.fill("input[name='LicensePlate']", PARK_PLATE)
            except:
                # Fallback til placeholder
                page.get_by_placeholder("Number plate", exact=False).fill(PARK_PLATE)
            
            # 4. UDFYLD EMAIL (NY FORBEDRET METODE)
            print(f"Indtaster email: {PARK_GUEST_EMAIL}...")
            email_success = False
            
            # Forsøg 1: Dansk placeholder
            if not email_success:
                try:
                    page.get_by_placeholder("Indtast email", exact=False).fill(PARK_GUEST_EMAIL)
                    print(" - Brugte dansk placeholder")
                    email_success = True
                except: pass

            # Forsøg 2: Engelsk placeholder
            if not email_success:
                try:
                    page.get_by_placeholder("Enter email", exact=False).fill(PARK_GUEST_EMAIL)
                    print(" - Brugte engelsk placeholder")
                    email_success = True
                except: pass

            # Forsøg 3: Find det sidste synlige input-felt med navnet 'Email'
            if not email_success:
                try:
                    # Der er ofte flere felter der hedder 'Email', men kvitteringen er typisk den sidste
                    inputs = page.locator("input[name='Email']")
                    count = inputs.count()
                    for i in range(count):
                        if inputs.nth(i).is_visible():
                            inputs.nth(i).fill(PARK_GUEST_EMAIL)
                            print(" - Brugte synligt input felt")
                            email_success = True
                except: pass

            if not email_success:
                print("⚠️ ADVARSEL: Kunne ikke finde email-feltet. Fortsætter uden kvittering.")

            # 5. TRYK OPRET
            print("Trykker på 'Opret P-tilladelse'...")
            
            opret_knap = page.get_by_role("button", name="Opret P-tilladelse")
            if opret_knap.is_visible():
                opret_knap.click()
            else:
                page.click("input[type='submit']")
            
            # 6. TJEK SUCCES
            print("Venter på bekræftelse...")
            page.wait_for_timeout(5000)
            
            content = page.content().lower()
            
            if "blev oprettet" in content or "succes" in content:
                print("✅ SUCCES! (Fundet i tekst)")
                send_discord(f"✅ **Gæsteparkering OPRETTET!**\nNummerplade: `{PARK_PLATE}`")
            elif "/manage" in page.url.lower() and "create" not in page.url.lower():
                print("✅ SUCCES! (Omdirigering)")
                send_discord(f"✅ **Parkering sandsynligvis oprettet** (Omdirigeret).")
            else:
                body_text = page.inner_text("body").replace("\n", " ")[:300]
                print(f"FEJL FUNDET I TEKST: {body_text}")
                sys.exit(1)

        except Exception as e:
            print(f"CRASH: {e}")
            sys.exit(1)
        finally:
            browser.close()

if __name__ == "__main__":
    run()
