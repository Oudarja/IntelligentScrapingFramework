# # ----------------------------------------------------------------------------------------------------------------

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
import mysql.connector
from mysql.connector import Error
import time
import random
import os
from scrapper_brand_name_alternative_allopathic import find_price, scrape_alter
 
# # ---------------------------
# # DB CONNECTION
# # ---------------------------
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root123",
            database="MedEx_db",
            port=3306
        )
        if connection.is_connected():
            print("MySQL Connected")
        return connection
    except Error as e:
        print("DB Connection Error:", e)
        return None

def load_netscape_cookies(file_path):
    cookies = []
    with open(file_path, 'r') as f:
        for line in f:
            if not line.startswith('#') and line.strip():
                parts = line.strip().split('\t')
                if len(parts) >= 7:
                    cookie = {
                        'name': parts[5],
                        'value': parts[6],
                        'domain': parts[0],
                        'path': parts[2],
                        'secure': parts[3] == 'TRUE',
                        'expiry': int(parts[4])
                    }
                    cookies.append(cookie)
    return cookies



def human_scroll(driver):
    """
    Mimics human scrolling:
    - Random step size (200–500px)
    - Random pause between steps (0.3–0.7s)
    - 20% chance: scroll back slightly (re-reading)
    - 10% chance: long pause (reading content)
    - Updates scroll_height dynamically (handles lazy-loaded content)
    """
    scroll_height = driver.execute_script("return document.body.scrollHeight")
    current = 0

    while current < scroll_height:
        # random downward step
        step = random.randint(200, 500)
        current = min(current + step, scroll_height)
        driver.execute_script(f"window.scrollTo(0, {current});")
        time.sleep(random.uniform(0.3, 0.7))

        # 20% chance: scroll back up slightly (like re-reading)
        if random.random() < 0.2:
            back = max(0, current - random.randint(100, 300))
            driver.execute_script(f"window.scrollTo(0, {back});")
            time.sleep(random.uniform(0.2, 0.5))
            driver.execute_script(f"window.scrollTo(0, {current});")
            time.sleep(random.uniform(0.2, 0.4))

        # 10% chance: longer pause as if reading
        if random.random() < 0.1:
            time.sleep(random.uniform(1.5, 3.5))

        # re-check height in case lazy content loaded
        scroll_height = driver.execute_script("return document.body.scrollHeight")

    # land at absolute bottom
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(random.uniform(0.5, 1.0))

# # ---------------------------
# # CAPTCHA HANDLER (MANUAL SAFE)
# # ---------------------------
def handle_captcha(driver):

    time.sleep(2)
    page = driver.page_source.lower()

    if "captcha" in page or "cf-turnstile" in page or "verify" in page:

        print("\n🚨 CAPTCHA DETECTED!")
        print("👉 Solve it manually in the browser window")
        print("👉 DO NOT close the browser")

        input("⏸ Press ENTER AFTER solving CAPTCHA...")

        time.sleep(5)

        # verify session still alive
        try:
            driver.current_url
            driver.page_source
            print("✅ CAPTCHA solved, session active\n")
            return True
        except:
            print("❌ Session lost after CAPTCHA")
            return False

    return True


def dismiss_popups(driver):
    """
    Automatically dismisses common popups:
    - Cookie consent banners
    - Newsletter/subscription modals
    - Login/register prompts
    - Notification permission dialogs
    - Overlay ads
    - Browser-level alert/confirm/prompt dialogs
    """

    # ── 1. Browser-level dialogs (alert/confirm/prompt) ──────────────────────
    try:
        alert = driver.switch_to.alert
        alert.dismiss()
        print("[POPUP] Browser alert dismissed")
        time.sleep(0.5)
    except:
        pass  # no browser dialog present

    # ── 2. Common close button selectors ─────────────────────────────────────
    close_selectors = [
        # generic close buttons
        "button.close",
        "button[aria-label='Close']",
        "button[aria-label='close']",
        "button[title='Close']",
        "button[title='close']",
        ".modal .close",
        ".popup .close",
        ".modal-close",
        ".popup-close",
        ".close-btn",
        ".btn-close",
        "[class*='close']",
        "[class*='dismiss']",
        "[id*='close']",
        "[id*='popup-close']",

        # cookie consent
        "button#accept-cookies",
        "button.accept-cookies",
        "button[id*='cookie']",
        "button[class*='cookie']",
        ".cookie-banner button",
        ".cookie-consent button",
        "#cookieConsent button",
        "#cookie-notice button",

        # newsletter / subscription
        ".newsletter-popup .close",
        ".subscription-popup .close",
        "[class*='newsletter'] button",
        "[class*='subscribe'] .close",

        # overlay dismiss areas
        ".modal-backdrop",
        ".popup-overlay",
        ".overlay-close",
    ]

    dismissed = 0
    for selector in close_selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for el in elements:
                if el.is_displayed() and el.is_enabled():
                    driver.execute_script("arguments[0].click();", el)
                    dismissed += 1
                    print(f"[POPUP] Closed via selector: {selector}")
                    time.sleep(0.3)
        except:
            pass

    # ── 3. Press Escape key (closes most modals) ──────────────────────────────
    try:
        from selenium.webdriver.common.keys import Keys
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        time.sleep(0.5)
    except:
        pass

    # ── 4. Remove overlay elements via JS (last resort) ───────────────────────
    try:
        driver.execute_script("""
            // Remove common overlay/modal/popup elements from DOM entirely
            const selectors = [
                '.modal', '.popup', '.overlay',
                '.cookie-banner', '.cookie-consent',
                '.newsletter-popup', '.subscribe-popup',
                '[class*="modal"]', '[class*="popup"]',
                '[class*="overlay"]', '[id*="modal"]',
                '[id*="popup"]', '[id*="overlay"]'
            ];
            selectors.forEach(sel => {
                document.querySelectorAll(sel).forEach(el => {
                    if (el.style.display !== 'none') {
                        el.remove();
                        console.log('Removed:', sel);
                    }
                });
            });

            // Also restore body scroll if popup locked it
            document.body.style.overflow = 'auto';
            document.documentElement.style.overflow = 'auto';
        """)
        print("[POPUP] JS cleanup executed")
    except:
        pass

    if dismissed == 0:
        print("[POPUP] No visible popups found")



# # ---------------------------
# # SCRAPER
# # ---------------------------
def scrape_allopathic(conn, handle_f_key, page_number):

    portal_name = "Medx Allopathic"
    # start from page 6
    base_url = f"https://medex.com.bd/brands?page={page_number}"

    options = Options()

    # ❗ IMPORTANT: keep headless OFF while debugging
    # options.add_argument("--headless=new")

    # # basic stability
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    # anti-detection (valid + useful)
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--user-data-dir=./chrome_profile")

    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    # optional but helpful
    options.add_argument("--disable-gpu")
    options.add_argument("--lang=en-US")

    # options.binary_location = tor_binary_path
    # options.set_preference('network.proxy.type', 1)
    # options.set_preference('network.proxy.socks', '127.0.0.1')
    # options.set_preference('network.proxy.socks_port', 9150)
    # options.set_preference("network.proxy.socks_remote_dns", True)


    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # 1. Open domain FIRST (required for cookie domain match)
    driver.get("https://medex.com.bd/")
    time.sleep(3)

    # ❌ DO NOT delete cookies
    # driver.delete_all_cookies()

    # 2. Load cookies
    my_cookies = load_netscape_cookies('medex.com.bd_cookies.txt')

    for cookie in my_cookies:
        try:
            cookie["domain"] = "medex.com.bd"

            # remove problematic fields
            if cookie.get("expiry") == 0:
                cookie.pop("expiry", None)

            driver.add_cookie(cookie)

        except Exception as e:
            print("Cookie skipped:", cookie.get("name"), e)

    # 3. Refresh instead of reloading homepage
    driver.refresh()
    time.sleep(3)

    cursor = conn.cursor()

    insert_query = """
    INSERT INTO Allopathic_Brand 
    (id, tablet_name, generic_name, strength, manufacturer_company, unit_price, strip_price)
    VALUES (%s,%s,%s,%s,%s,%s,%s)
    """

    url = base_url
    # as from page 14
    has_pagination = True

    while has_pagination:

        time.sleep(random.uniform(5, 10))

        driver.get(url)
        # ---------------------------
        # WAIT FOR PAGE LOAD
        # ---------------------------
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
        except:
            print("Page load timeout")
            break

        dismiss_popups(driver) 
        
        # CAPTCHA check
        if not handle_captcha(driver):
            print("❌ Session broken after CAPTCHA")
            break

        dismiss_popups(driver) 

        # ✅ Human scroll after page loads
        human_scroll(driver)  

        dismiss_popups(driver) 

        # ---------------------------
        # BOT BLOCK CHECK
        # ---------------------------
        page_text = driver.page_source.lower()
        if "unusual" in page_text or "captcha" in page_text or "verify" in page_text:
            print("🚨 BLOCKED by website (bot detection). Stopping scraper.")
            break

         # ---------------- pagination ----------------
        try:
            pagination = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "ul.pagination"))
            )
        except TimeoutException:
            print("Pagination not found → maybe last page or blocked")
            pagination = None

        items = pagination.find_elements(By.TAG_NAME, "li")

        active_index = None

        for i, li in enumerate(items):
            if "active" in li.get_attribute("class"):
                active_index = i
                break

        if active_index is not None and active_index + 1 < len(items):
            
            next_li = items[active_index + 1]

            # check if next_li is disabled
            # if "disabled" in next_li.get_attribute("class"):
            #     print("No more pages → reached last page")
            #     break

            try:
                url = next_li.find_element(By.TAG_NAME, "a").get_attribute("href")
            except:
                url = None
        
        # ---------------------------
        # FIND CARDS
        # ---------------------------
        cards = driver.find_elements(By.CLASS_NAME, "hoverable-block")

        print(f"Found {len(cards)} cards in {portal_name}")

        if len(cards) == 0:
            print("⚠️ No cards found → possible block or wrong selector")
            break

        # links = []

        # for card in cards:
        #     href=card.get_attribute("href")
        #     links.append(href)

        data = []

        # ---------------------------
        # SCRAPE CARDS
        # ---------------------------
        for card in  cards:

            try:
                title = card.find_element(By.CLASS_NAME, "data-row-top").text.strip()
            except:
                title = "N/A"

            try:
                strength = card.find_element(By.CLASS_NAME, "data-row-strength").text.strip()
            except:
                strength = "N/A"

            try:
                elements = card.find_elements(By.CLASS_NAME, "col-xs-12")
                generic_name = elements[2].text if len(elements) > 2 else "N/A"
            except:
                generic_name = "N/A"

            try:
                company_name = card.find_element(By.CLASS_NAME, "data-row-company").text.strip()
            except:
                company_name = "N/A"
            
            try:
                href=card.get_attribute("href")
            except:
                href="N/A"
            
            # extract pagination

            
            data.append((title, strength, generic_name, company_name, href))

        
        for item in data:

            title, strength, generic_name, company_name, link = item

            time.sleep(random.uniform(5, 10))

            unit_price, strip_price = find_price(driver,link)

            medicine_items = {
                "title": title,
                "tablet strength": strength,
                "generic name": generic_name,
                "company_name": company_name,
                "unit_price": unit_price,
                "strip_price": strip_price
            }

            print(medicine_items)

            cursor.execute(insert_query, (
                handle_f_key,
                medicine_items["title"],
                medicine_items["generic name"],
                medicine_items["tablet strength"],
                medicine_items["company_name"],
                medicine_items["unit_price"],
                medicine_items["strip_price"]
            ))

            conn.commit()

            time.sleep(random.uniform(5, 10))

            scrape_alter(driver,link, generic_name, handle_f_key, conn)

            handle_f_key += 1

            # small delay to avoid bot detection
            # time.sleep(random.uniform(0.5, 1.5))

        if url is None:
            break

        # if url == base_url:
        #     print("No next page found → reached last page")
        #     break

        page_number=page_number+1

        print(f"------------------------------------------------Goes to page number----------------------------------------------- {page_number}")

    driver.quit()


# ---------------------------
# MAIN
# ---------------------------
if __name__ == "__main__":

    conn = get_db_connection()

    if conn is None:
        exit()
    
    handle_f_key = 3388
    page_number = 114

    scrape_allopathic(conn, handle_f_key, page_number)

    if conn.is_connected():
        conn.close()
        print("DB connection closed")


# # # uvicorn main:app --host 0.0.0.0 --port 8000
# # # http://192.168.30.85:8000/predict/lstm