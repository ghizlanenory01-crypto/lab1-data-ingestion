"""
Lab 1 - Part 1.3: Dynamic Web Scraping with Selenium
Target: ProductHunt - Mental Health AI apps
"""

import time
import json
import csv
import os
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    StaleElementReferenceException,
    ElementClickInterceptedException,
)
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# Configuration
BASE_URL = "https://www.producthunt.com/search?q=mental+health+ai"
WAIT_TIMEOUT = 15
PAGE_LOAD_SLEEP = 5
OUTPUT_JSON = "producthunt_raw.json"
OUTPUT_CSV = "producthunt_products.csv"
DETAILS_DIR = "product_details"


def init_driver(headless=False):
    """
    Initialize Selenium Chrome WebDriver.
    headless=False : Chrome window is visible (better against bot detection)
    headless=True  : Chrome runs in background (may be blocked by Cloudflare)
    """
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/147.0.0.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def safe_find_text(parent, by, selector, default="N/A"):
    """Safely get element text, returns default if not found."""
    try:
        return parent.find_element(by, selector).text.strip()
    except NoSuchElementException:
        return default


def safe_find_attr(parent, by, selector, attr, default="N/A"):
    """Safely get element attribute, returns default if not found."""
    try:
        return parent.find_element(by, selector).get_attribute(attr) or default
    except NoSuchElementException:
        return default


def extract_products_from_page(driver):
    """
    Extract product data from current page using BeautifulSoup.
    We parse the page source with BS4 since Selenium selectors
    are unreliable with ProductHunt's dynamic CSS class names.
    """
    products = []
    time.sleep(PAGE_LOAD_SLEEP)

    # Save page source for debugging
    page_source = driver.page_source
    with open("page_debug.html", "w", encoding="utf-8") as f:
        f.write(page_source)

    # Parse with BeautifulSoup
    soup = BeautifulSoup(page_source, "html.parser")

    # Find all product name spans (class: text-base font-semibold text-dark-gray)
    name_spans = soup.find_all("span", class_=lambda c: c and
        "text-base" in c and "font-semibold" in c and "text-dark-gray" in c)

    print("  Found " + str(len(name_spans)) + " product names on this page.")

    for idx, name_span in enumerate(name_spans):
        try:
            name = name_span.get_text(strip=True)

            # Tagline is the next sibling span with text-sm
            tagline = "N/A"
            parent_div = name_span.parent
            if parent_div:
                tagline_span = parent_div.find("span", class_=lambda c: c and
                    "text-sm" in c and "font-normal" in c)
                if tagline_span:
                    tagline = tagline_span.get_text(strip=True)

            # Find the link to the product page
            url = "N/A"
            # Go up to find the anchor tag
            ancestor = name_span
            for _ in range(5):
                ancestor = ancestor.parent
                if ancestor and ancestor.name == "a":
                    url = ancestor.get("href", "N/A")
                    break

            # Make URL absolute
            if url != "N/A" and url.startswith("/"):
                url = "https://www.producthunt.com" + url

            product = {
                "id": str(idx + 1),
                "name": name,
                "tagline": tagline,
                "url": url,
                "votes": "N/A",
                "topics": [],
                "scraped_at": datetime.utcnow().isoformat(),
            }

            if product["name"]:
                products.append(product)
                print("  + " + name + " | " + tagline[:50])

        except Exception as e:
            print("  [WARNING] Error on item " + str(idx) + ": " + str(e))
            continue

    return products


def navigate_to_next_page(driver, current_page):
    """
    Click the Next button to navigate to the next page.
    Waits until the button is clickable before interacting.
    """
    try:
        next_button = WebDriverWait(driver, WAIT_TIMEOUT).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "a[rel='next'], button[aria-label='Next page']")
            )
        )
        driver.execute_script("arguments[0].click();", next_button)
        time.sleep(PAGE_LOAD_SLEEP)
        print("  Navigated to page " + str(current_page + 1))
        return True
    except (TimeoutException, NoSuchElementException):
        print("  No Next button found. Last page reached.")
        return False
    except ElementClickInterceptedException:
        try:
            btn = driver.find_element(By.CSS_SELECTOR, "a[rel='next']")
            driver.execute_script("arguments[0].click();", btn)
            time.sleep(PAGE_LOAD_SLEEP)
            return True
        except Exception as e:
            print("  [ERROR] Navigation failed: " + str(e))
            return False


def scrape_product_detail(driver, product):
    """
    Visit individual product page to extract:
    - Full description
    - Website URL
    - Makers
    - User reviews/comments
    """
    detail = product.copy()
    detail["description"] = "N/A"
    detail["reviews"] = []
    detail["makers"] = []
    detail["website_url"] = "N/A"

    url = product.get("url", "N/A")
    if url == "N/A" or not url.startswith("http"):
        return detail

    try:
        driver.get(url)
        time.sleep(4)

        page_source = driver.page_source
        soup = BeautifulSoup(page_source, "html.parser")

        # Description - look for long text paragraphs
        desc_candidates = soup.find_all("p")
        for p in desc_candidates:
            text = p.get_text(strip=True)
            if len(text) > 50:
                detail["description"] = text
                break

        # Website URL via Selenium
        detail["website_url"] = safe_find_attr(
            driver, By.CSS_SELECTOR,
            "a[data-test='visit-website-button'], a[href*='ref=producthunt']",
            "href"
        )

        # Makers
        try:
            makers = driver.find_elements(
                By.CSS_SELECTOR,
                "[data-test='maker-card'] [data-test='user-name']"
            )
            detail["makers"] = [m.text.strip() for m in makers if m.text.strip()]
        except NoSuchElementException:
            pass

        # Reviews/comments
        try:
            comments = driver.find_elements(
                By.CSS_SELECTOR, "[data-test='comment-item']"
            )
            for comment in comments[:10]:
                review = {
                    "author": safe_find_text(
                        comment, By.CSS_SELECTOR, "[data-test='user-name']"
                    ),
                    "body": safe_find_text(
                        comment, By.CSS_SELECTOR, "[data-test='comment-body']"
                    ),
                }
                if review["body"] != "N/A":
                    detail["reviews"].append(review)
        except NoSuchElementException:
            pass

    except TimeoutException:
        print("  [WARNING] Timeout on: " + url)
    except Exception as e:
        print("  [ERROR] " + str(e))

    return detail


def append_to_json(filepath, new_data):
    """
    Append records to JSON progressively to avoid data loss on crash.
    """
    existing = []
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except json.JSONDecodeError:
            existing = []
    existing.extend(new_data)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    print("  JSON updated: " + str(len(existing)) + " records")


def save_product_detail_json(product, output_dir):
    """Save individual product data to its own JSON file."""
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, str(product.get("id", "unknown")) + ".json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(product, f, ensure_ascii=False, indent=2)


def json_to_csv(json_filepath, csv_filepath):
    """Parse JSON and export to flat CSV file."""
    if not os.path.exists(json_filepath):
        print("[ERROR] JSON not found: " + json_filepath)
        return
    with open(json_filepath, "r", encoding="utf-8") as f:
        products = json.load(f)
    if not products:
        print("[WARNING] No data to export.")
        return

    fieldnames = [
        "id", "name", "tagline", "url", "votes", "topics",
        "description", "website_url", "makers",
        "review_count", "first_review", "scraped_at"
    ]
    with open(csv_filepath, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for p in products:
            reviews = p.get("reviews", [])
            row = {
                "id": p.get("id", ""),
                "name": p.get("name", ""),
                "tagline": p.get("tagline", ""),
                "url": p.get("url", ""),
                "votes": p.get("votes", ""),
                "topics": "; ".join(p.get("topics", [])),
                "description": p.get("description", ""),
                "website_url": p.get("website_url", ""),
                "makers": "; ".join(p.get("makers", [])),
                "review_count": len(reviews),
                "first_review": reviews[0].get("body", "") if reviews else "",
                "scraped_at": p.get("scraped_at", ""),
            }
            writer.writerow(row)
    print("CSV exported: " + csv_filepath + " (" + str(len(products)) + " rows)")


def main():
    print("=" * 60)
    print("  Lab 1.3 - Dynamic Scraper: ProductHunt Mental Health AI")
    print("=" * 60)

    driver = init_driver(headless=False)
    print("\n[INFO] Browser initialized (headless=False)")

    all_products = []

    try:
        # STEP 1: Navigate to search page
        print("\n[STEP 1] Navigating to ProductHunt search page...\n")
        driver.get(BASE_URL)
        time.sleep(PAGE_LOAD_SLEEP)

        with open("producthunt_page_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print("[INFO] Page source saved to producthunt_page_source.html")

        # STEP 2: Extract products from multiple pages
        print("\n[STEP 2] Extracting products from search results...\n")
        for page_num in range(1, 6):
            print("\n--- Page " + str(page_num) + " ---")
            products = extract_products_from_page(driver)
            all_products.extend(products)
            append_to_json(OUTPUT_JSON, products)

            if page_num < 5:
                has_next = navigate_to_next_page(driver, page_num)
                if not has_next:
                    print("[INFO] No more pages.")
                    break

        print("\n[INFO] Total products collected: " + str(len(all_products)))

        # STEP 3: Visit each product page
        print("\n[STEP 3] Scraping individual product pages...\n")
        enriched = []
        for i, product in enumerate(all_products):
            print("  [" + str(i+1) + "/" + str(len(all_products)) + "] " + product.get("name", "?"))
            detailed = scrape_product_detail(driver, product)
            enriched.append(detailed)
            save_product_detail_json(detailed, DETAILS_DIR)

        # STEP 4: Save enriched JSON
        print("\n[STEP 4] Saving enriched JSON...\n")
        with open("producthunt_enriched.json", "w", encoding="utf-8") as f:
            json.dump(enriched, f, ensure_ascii=False, indent=2)
        print("producthunt_enriched.json saved (" + str(len(enriched)) + " products)")

        # STEP 5: Export to CSV
        print("\n[STEP 5] Exporting to CSV...\n")
        json_to_csv("producthunt_enriched.json", OUTPUT_CSV)

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted. Saving progress...")
        with open("producthunt_partial.json", "w", encoding="utf-8") as f:
            json.dump(all_products, f, ensure_ascii=False, indent=2)

    finally:
        driver.quit()
        print("\n[INFO] Browser closed. Done.")
        print("=" * 60)


if __name__ == "__main__":
    main()
