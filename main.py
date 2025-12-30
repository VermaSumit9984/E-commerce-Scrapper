import requests
from bs4 import BeautifulSoup
import csv
import argparse
import os
import datetime
import time
import random


# ------------------------------------------------------------
# 🧩 Function 1: Fetch availability from each product page
# ------------------------------------------------------------
def get_availability(product_url, headers):
    """
    Visit the product's detail page and extract availability text.
    """
    try:
        res = requests.get(product_url, headers=headers, timeout=10)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, "html.parser")
            avail_tag = soup.find(id="availability")
            if avail_tag:
                return avail_tag.get_text(strip=True)
        return "N/A"
    except Exception:
        return "N/A"


# ------------------------------------------------------------
# 🧩 Function 2: Fetch HTML content with retry mechanism
# ------------------------------------------------------------
def fetch_html(url, headers, retries=3):
    session = requests.Session()
    for attempt in range(retries):
        try:
            response = session.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                return response.text
            else:
                print(f"Attempt {attempt + 1}: Failed with {response.status_code}")
        except requests.RequestException as e:
            print(f"Attempt {attempt + 1}: Error {e}")
        time.sleep(random.uniform(2, 5))  # delay before retry
    return None


# ------------------------------------------------------------
# 🧩 Function 3: Extract product details from a single search page
# ------------------------------------------------------------
def scrape_products_from_page(html, headers):
    soup = BeautifulSoup(html, "html.parser")
    products = []

    product_divs = soup.find_all("div", {"data-component-type": "s-search-result"})

    for item in product_divs[:10]:
        # --- Product Name ---
        name_tag = item.find("h2")
        product_name = name_tag.get_text(strip=True) if name_tag else "N/A"

        # --- Product URL ---
        link_tag = item.find("a", href=True)
        product_url = "https://www.amazon.in" + link_tag["href"] if link_tag else "N/A"

        # --- Price ---
        price_tag = item.find("span", class_="a-price-whole")
        price = price_tag.get_text(strip=True) if price_tag else "N/A"

        # --- Rating ---
        rating_tag = item.find("span", class_="a-icon-alt")
        rating = rating_tag.get_text(strip=True) if rating_tag else "N/A"

        # --- Availability ---
        availability = get_availability(product_url, headers)
        time.sleep(2)  # avoid hitting Amazon too fast

        products.append({
            "Product Name": product_name,
            "Price": price,
            "Rating": rating,
            "Availability": availability,
            "Product URL": product_url
        })

    return products


# ------------------------------------------------------------
# 🧩 Function 4: Check if next page exists
# ------------------------------------------------------------
def soup_has_next_page(html):
    soup = BeautifulSoup(html, "html.parser")
    next_page = soup.find("a", {"aria-label": "Go to next page"})
    return next_page is not None


# ------------------------------------------------------------
# 🚀 Main Function
# ------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Amazon Product Scraper")
    parser.add_argument("--url", required=True, help="Amazon search/category URL")
    parser.add_argument("--output", required=True, help="Output folder path")
    args = parser.parse_args()

    # Set browser-like headers
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/125.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
        "DNT": "1",
    }

    all_products = []
    page = 1

    while True:
        page_url = f"{args.url}&page={page}"
        print(f"\n🧭 Scraping Page {page}: {page_url}")
        html = fetch_html(page_url, headers)

        if not html:
            print("❌ Failed to fetch this page, stopping.")
            break

        products = scrape_products_from_page(html, headers)
        print(f"✅ Found {len(products)} products on this page.")

        if not products:
            break

        all_products.extend(products)

        if not soup_has_next_page(html):
            break

        page += 1
        time.sleep(random.uniform(2, 5))

    # Ensure output folder exists
    os.makedirs(args.output, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(args.output, f"products_{timestamp}.csv")

    # Save to CSV
    with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
        fieldnames = ["Product Name", "Price", "Rating", "Availability", "Product URL"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_products)

    print(f"\n📦 Saved {len(all_products)} products to {output_file}")


# ------------------------------------------------------------
# 🏁 Script Entry Point
# ------------------------------------------------------------
if __name__ == "__main__":
    main()
