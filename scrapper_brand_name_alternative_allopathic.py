from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import time
import random

# # # ---------------------------
# # # CAPTCHA HANDLER (MANUAL SAFE)
# # # ---------------------------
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




def scrape_alternative_allopathic(url, driver, gen_name, f_key,db_conn):

    driver.set_page_load_timeout(60)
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
    
    dismiss_popups(driver)
    
    # CAPTCHA check
    if not handle_captcha(driver):
        print("❌ Session broken after CAPTCHA")
    
    human_scroll(driver)  # scroll to load all content

    dismiss_popups(driver)


    alter_medicine_items = []

    cursor = db_conn.cursor()

    insert_query = """
    INSERT INTO Alternate_Brand_Allopathic (allopathic_id, tablet_name, generic_name,strength,manufacturer_company,unit_price)
    VALUES (%s, %s, %s, %s, %s, %s)
    """

    try:
        tbody = driver.find_element(By.ID, "gwb-body")
        rows = tbody.find_elements(By.TAG_NAME, "tr")
    except Exception as e:
        print("Table not found:", e)
        return []

    for row in rows:

        name = None
        strength = None
        company = None
        price_values = []
        other_index = 0  # reset per row

        tds = row.find_elements(By.TAG_NAME, "td")

        for td in tds:

            col = td.get_attribute("data-col")
            class_attr = td.get_attribute("class")
            style_attr = td.get_attribute("style")

            # -----------------------
            # NAME
            # -----------------------
            if col == "name":
                name = td.text.strip()

            # -----------------------
            # PRICE
            # -----------------------
            elif col == "price":
                spans = td.find_elements(By.TAG_NAME, "span")
                for span in spans:
                    if not span.get_attribute("class") and not span.get_attribute("style"):
                        text = span.text.strip()
                        if text:
                            price_values.append(text)

            # -----------------------
            # OTHER TD
            # -----------------------
            else:
                if not class_attr and not style_attr:
                    text = td.text.strip()
                    if text:
                        if other_index == 1:
                            strength = text
                        elif other_index == 2:
                            company = text
                        other_index += 1

        # safe price extraction
        price = price_values[0] if price_values else None

        item = {
            "allopathic_id": f_key,
            "name": name,
            "strength": strength,
            "generic name": gen_name,
            "company": company,
            "price": price
        }

        # print(item)
        # alter_medicine_items.append(item)
    
    # store alternative in to DB

        # for item in item:
        cursor.execute(insert_query, (
            item["allopathic_id"],
            item["name"],
            item["generic name"],
            item["strength"],
            item["company"],
            item["price"]
        ))
        
    
    db_conn.commit()

    # print(f"✅ Inserted {len(item)} records into DB")
    # return alter_medicine_items

def find_price(driver,url):

    # driver= webdriver.Chrome(service=Service(ChromeDriverManager().install()),options=options)
    driver.set_page_load_timeout(60)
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
    
    dismiss_popups(driver) 
    
    # CAPTCHA check
    if not handle_captcha(driver):
        print("❌ Session broken after CAPTCHA")


    dismiss_popups(driver) 

    
    human_scroll(driver)  # scroll to load all content

    dismiss_popups(driver) 
    
    try:
        price_card = driver.find_element(By.CLASS_NAME, "package-container")
    except Exception as e:
        print(f"Failed to find container: {e}")
        return None, None

    # -------------------------
    # Extract price FIRST
    # -------------------------
    values = []

    spans = price_card.find_elements(By.TAG_NAME, "span")

    for span in spans:
        class_attr = span.get_attribute("class")
        style_attr = span.get_attribute("style")

        if not class_attr and not style_attr:
            text = span.text.strip()
            if text:
                values.append(text)

    unit_price = values[0] if len(values) > 0 else None
    strip_price = values[1] if len(values) > 1 else None

    # driver.quit()

    return unit_price,strip_price


def scrape_alter(driver, url, gen_name, f_key, db_conn):

    driver.set_page_load_timeout(60)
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

    dismiss_popups(driver)
    
    # CAPTCHA check
    if not handle_captcha(driver):
        print("❌ Session broken after CAPTCHA")

    dismiss_popups(driver) 


    try:
        alter_cards = driver.find_elements(By.CLASS_NAME, "similar-brands")

        if not alter_cards:
            print("No similar brands found")
            return

        alter_card = alter_cards[0]

        a_tag = alter_card.find_element(By.TAG_NAME, "a")
        alter_url = a_tag.get_attribute("href")

        time.sleep(random.uniform(3, 15))
        scrape_alternative_allopathic(alter_url, driver, gen_name, f_key, db_conn)

    except Exception as e:
        print(f"Alternative scraping failed: {e}")

   
# --------------------------------------------------------------------------------------------------------------------------



# ----------------------------------------------------------------------------------------------------------------
# Helper: find unit/strip price + scrape alternative brands
# Used by scrapper_allopathic.py
# ----------------------------------------------------------------------------------------------------------------

# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from mysql.connector import Error
# import time
# import random

# # ---------------------------
# # FIND UNIT + STRIP PRICE
# # ---------------------------
# def find_price(driver, url):
#     """
#     Opens the medicine detail page and extracts unit price and strip price.
#     Returns (unit_price, strip_price) — either may be None if not found.
#     """
#     try:
#         driver.set_page_load_timeout(60)
#         driver.get(url)

#         WebDriverWait(driver, 10).until(
#             EC.presence_of_element_located((By.TAG_NAME, "body"))
#         )
#     except Exception as e:
#         print(f"find_price: page load failed for {url} → {e}")
#         return None, None

#     try:
#         price_card = driver.find_element(By.CLASS_NAME, "package-container")
#     except Exception as e:
#         print(f"find_price: price container not found → {e}")
#         return None, None

#     values = []
#     spans = price_card.find_elements(By.TAG_NAME, "span")

#     for span in spans:
#         class_attr = span.get_attribute("class")
#         style_attr = span.get_attribute("style")

#         # only plain spans carry the actual price text
#         if not class_attr and not style_attr:
#             text = span.text.strip()
#             if text:
#                 values.append(text)

#     unit_price  = values[0] if len(values) > 0 else None
#     strip_price = values[1] if len(values) > 1 else None

#     return unit_price, strip_price


# # ---------------------------
# # SCRAPE ALTERNATIVE BRANDS TABLE
# # ---------------------------
# def scrape_alternative_allopathic(url, driver, gen_name, f_key, db_conn):
#     """
#     Opens the 'similar brands' comparison page and inserts each row
#     into Alternate_Brand_Allopathic.
#     """
#     try:
#         driver.set_page_load_timeout(60)
#         driver.get(url)

#         WebDriverWait(driver, 10).until(
#             EC.presence_of_element_located((By.TAG_NAME, "body"))
#         )
#     except Exception as e:
#         print(f"scrape_alternative_allopathic: page load failed → {e}")
#         return

#     insert_query = """
#     INSERT INTO Alternate_Brand_Allopathic
#         (allopathic_id, tablet_name, generic_name, strength, manufacturer_company, unit_price)
#     VALUES (%s, %s, %s, %s, %s, %s)
#     """

#     try:
#         tbody = driver.find_element(By.ID, "gwb-body")
#         rows  = tbody.find_elements(By.TAG_NAME, "tr")
#     except Exception as e:
#         print(f"scrape_alternative_allopathic: table not found → {e}")
#         return

#     cursor = db_conn.cursor()

#     for row in rows:

#         # time.sleep(random.uniform(3, 5))

#         name         = None
#         strength     = None
#         company      = None
#         price_values = []

#         # FIX: track non-special tds starting at index 0
#         # The table has unnamed tds in order: [0]=something_skippable, [1]=strength, [2]=company
#         # We count only tds that have no class AND no style (the plain data cells)
#         plain_td_index = 0

#         tds = row.find_elements(By.TAG_NAME, "td")

#         for td in tds:
#             col        = td.get_attribute("data-col")
#             class_attr = td.get_attribute("class")
#             style_attr = td.get_attribute("style")

#             if col == "name":
#                 name = td.text.strip()

#             elif col == "price":
#                 spans = td.find_elements(By.TAG_NAME, "span")
#                 for span in spans:
#                     if not span.get_attribute("class") and not span.get_attribute("style"):
#                         text = span.text.strip()
#                         if text:
#                             price_values.append(text)

#             else:
#                 # plain tds with no class/style hold strength and company
#                 if not class_attr and not style_attr:
#                     text = td.text.strip()
#                     if text:
#                         # FIX: index 0 = strength, index 1 = company
#                         # (original code checked 1 and 2, skipping 0 entirely)
#                         if plain_td_index == 0:
#                             strength = text
#                         elif plain_td_index == 1:
#                             company = text
#                         plain_td_index += 1

#         price = price_values[0] if price_values else None

#         item = {
#             "allopathic_id": f_key,
#             "name":          name,
#             "strength":      strength,
#             "generic name":  gen_name,
#             "company":       company,
#             "price":         price,
#         }

#         print(item)

#         # FIX: wrap every insert in try/except with rollback so one bad row
#         # doesn't corrupt the whole transaction
#         try:
#             cursor.execute(insert_query, (
#                 item["allopathic_id"],
#                 item["name"],
#                 item["generic name"],
#                 item["strength"],
#                 item["company"],
#                 item["price"],
#             ))
#             db_conn.commit()
#         except Error as db_err:
#             print(f"scrape_alternative_allopathic: DB insert error → {db_err}")
#             db_conn.rollback()


# # ---------------------------
# # ENTRY POINT CALLED BY MAIN SCRAPER
# # ---------------------------
# def scrape_alter(driver, url, gen_name, f_key, db_conn):
#     """
#     From the medicine detail page, finds the 'similar brands' link
#     and kicks off scrape_alternative_allopathic().
#     """
#     try:
#         driver.set_page_load_timeout(60)
#         driver.get(url)

#         WebDriverWait(driver, 10).until(
#             EC.presence_of_element_located((By.TAG_NAME, "body"))
#         )
#     except Exception as e:
#         print(f"scrape_alter: page load failed → {e}")
#         return

#     try:
#         alter_cards = driver.find_elements(By.CLASS_NAME, "similar-brands")

#         if not alter_cards:
#             print("scrape_alter: no similar brands section found")
#             return

#         a_tag     = alter_cards[0].find_element(By.TAG_NAME, "a")
#         alter_url = a_tag.get_attribute("href")

#         if not alter_url:
#             print("scrape_alter: similar-brands link has no href")
#             return
        
#         time.sleep(random.uniform(3, 15))
#         scrape_alternative_allopathic(alter_url, driver, gen_name, f_key, db_conn)
        

#     except Exception as e:
#         print(f"scrape_alter: failed → {e}")



