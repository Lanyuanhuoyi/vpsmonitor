#!/usr/bin/env python3
"""
GreenCloudVPS 12th Birthday Sale Monitor
Monitors Tokyo, JP (IIJ) and Tokyo, JP (Softbank) routes, refreshing every 30 seconds.
"""

from datetime import datetime
import threading
import time
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template

try:
    import cloudscraper  # type: ignore
except ImportError:  # pragma: no cover - fallback handled at runtime
    cloudscraper = None

app = Flask(__name__)

# Monitoring configuration
BASE_URL = "https://greencloudvps.com"
TARGET_URL = f"{BASE_URL}/billing/index.php?rp=/store/12th-birthday-sale"
UPDATE_INTERVAL_SECONDS = 30
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

# Keywords for matching the desired routes
ROUTE_KEYWORDS = {
    "Tokyo, JP (IIJ)": [
        "Tokyo, JP (IIJ)",
        "Tokyo, JP IIJ",
        "Tokyo, JP IIJ Line",
    ],
    "Tokyo, JP (Softbank)": [
        "Tokyo, JP (Softbank)",
        "Tokyo, JP Softbank",
        "Tokyo, JP Softbank Line",
    ],
}
ROUTE_ORDER = ["Tokyo, JP (IIJ)", "Tokyo, JP (Softbank)"]

# Shared state for the latest scrape results
latest_data = {
    "status": "initializing",
    "last_updated": None,
    "routes": [],
    "products": [],
    "total_products": 0,
    "in_stock_products": 0,
    "total_available_units": 0,
}

def fetch_page_html() -> str:
    """Retrieve the HTML for the target store page with graceful fallbacks."""
    errors = []

    try:
        response = requests.get(TARGET_URL, headers=REQUEST_HEADERS, timeout=30)
        response.raise_for_status()
        if "Just a moment" not in response.text:
            return response.text
        errors.append("Cloudflare challenge detected on initial request")
    except requests.RequestException as exc:  # pragma: no cover - network dependent
        errors.append(f"Requests error: {exc}")

    if cloudscraper is not None:
        try:
            scraper = cloudscraper.create_scraper()
            response = scraper.get(TARGET_URL, headers=REQUEST_HEADERS, timeout=30)
            response.raise_for_status()
            if "Just a moment" in response.text:
                errors.append("Cloudflare challenge persisted after cloudscraper attempt")
            else:
                return response.text
        except Exception as exc:  # pragma: no cover - network dependent
            errors.append(f"Cloudscraper error: {exc}")
    else:
        errors.append("cloudscraper package not available")

    error_message = "Unable to fetch product page"
    if errors:
        error_message += ": " + " | ".join(str(e) for e in errors)
    raise RuntimeError(error_message)

def normalize_route(value: str | None) -> str | None:
    """Map a raw location string to the canonical route name."""
    if not value:
        return None
    normalized = value.lower()
    for route_name, keywords in ROUTE_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in normalized:
                return route_name
    return None

def extract_price_and_cycle(pricing_block) -> tuple[str, str]:
    """Derive the price and billing cycle from the pricing block."""
    if pricing_block is None:
        return "Unknown", "Unknown"

    price_text = "Unknown"
    cycle_text = "Unknown"

    price_span = pricing_block.select_one(".price")
    if price_span:
        extracted_price = price_span.get_text(strip=True)
        if extracted_price:
            price_text = extracted_price

        cycle_fragments: list[str] = []
        for sibling in price_span.next_siblings:
            if isinstance(sibling, str):
                candidate = sibling.strip()
                if candidate:
                    cycle_fragments.append(candidate)
            else:
                try:
                    candidate = sibling.get_text(strip=True)
                except AttributeError:
                    candidate = ""
                if candidate:
                    cycle_fragments.append(candidate)
        if cycle_fragments:
            cycle_text = " ".join(cycle_fragments)
    else:
        combined = pricing_block.get_text(separator=" ", strip=True)
        if combined:
            parts = combined.split()
            if parts:
                price_text = parts[0]
                if len(parts) > 1:
                    cycle_text = " ".join(parts[1:])

    return price_text or "Unknown", cycle_text or "Unknown"

def extract_stock_count(stock_text: str | None) -> int | None:
    """Convert a stock string like '3 Available' into an integer."""
    if not stock_text:
        return None
    match = re.search(r"(\d+)", stock_text)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None
    return None

def parse_products(html: str) -> dict:
    """Parse the store HTML and return structured product data."""
    soup = BeautifulSoup(html, "lxml")

    route_products: dict[str, list[dict]] = {route: [] for route in ROUTE_ORDER}
    all_products: list[dict] = []

    for product in soup.select("div.product"):
        name_element = product.select_one('[id$="-name"], .package-name, header h3')
        if not name_element:
            continue
        plan_name = name_element.get_text(strip=True)

        raw_location = None
        for feature in product.select("li"):
            feature_text = feature.get_text(" ", strip=True)
            if "Location" in feature_text:
                value_element = feature.select_one(".feature-value")
                raw_location = value_element.get_text(strip=True) if value_element else feature_text.replace("Location", "").strip()
                break

        route_name = normalize_route(raw_location) or normalize_route(plan_name)
        if route_name not in ROUTE_ORDER:
            continue

        pricing_block = product.select_one(".product-pricing")
        price_text, cycle_text = extract_price_and_cycle(pricing_block)

        stock_element = product.select_one(".qty")
        stock_label = stock_element.get_text(strip=True) if stock_element else "Unavailable"
        stock_count = extract_stock_count(stock_label)

        order_button = product.select_one("a.btn-order-now, a.btn")
        purchase_url = None
        if order_button and order_button.get("href"):
            purchase_url = urljoin(BASE_URL, order_button["href"])

        in_stock = stock_count is not None and stock_count > 0

        product_info = {
            "plan_name": plan_name,
            "location": route_name,
            "raw_location": raw_location or route_name,
            "price": price_text,
            "billing_cycle": cycle_text,
            "stock": stock_label,
            "stock_count": stock_count,
            "in_stock": in_stock,
            "purchase_url": purchase_url if in_stock else None,
        }

        route_products.setdefault(route_name, []).append(product_info)
        all_products.append(product_info)

    # Sort products inside each route by plan name for stable presentation
    for products in route_products.values():
        products.sort(key=lambda item: item["plan_name"])  # type: ignore[arg-type]

    routes_list = []
    for route_name in ROUTE_ORDER:
        products = route_products.get(route_name, [])
        available_products = sum(1 for item in products if item.get("in_stock"))
        available_units = sum(item.get("stock_count") or 0 for item in products)
        routes_list.append({
            "route_name": route_name,
            "products": products,
            "total_products": len(products),
            "available_products": available_products,
            "available_units": available_units,
        })

    total_products = len(all_products)
    in_stock_products = sum(1 for item in all_products if item.get("in_stock"))
    total_available_units = sum(item.get("stock_count") or 0 for item in all_products)

    return {
        "routes": routes_list,
        "products": all_products,
        "total_products": total_products,
        "in_stock_products": in_stock_products,
        "total_available_units": total_available_units,
    }

def update_data() -> None:
    """Scrape the latest data and update the shared state."""
    global latest_data
    try:
        html = fetch_page_html()
        parsed = parse_products(html)
        latest_data = {
            **parsed,
            "status": "success",
            "last_updated": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        }
        print(f"[{latest_data['last_updated']}] Successfully refreshed data")
    except Exception as exc:  # pragma: no cover - network dependent
        error_timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        print(f"[{error_timestamp}] Failed to refresh data: {exc}")
        latest_data.update({
            "status": "error",
            "error": str(exc),
            "last_updated": error_timestamp,
        })

def background_updater() -> None:
    """Continuously refresh the data in the background."""
    while True:
        update_data()
        time.sleep(UPDATE_INTERVAL_SECONDS)

@app.route("/")
def index():
    """Render the dashboard."""
    return render_template("index.html")

@app.route("/api/data")
def get_data():
    """Return the latest scrape as JSON."""
    return jsonify(latest_data)

@app.route("/api/refresh", methods=["GET", "POST"])
def refresh_data():
    """Trigger a manual refresh."""
    update_data()
    return jsonify({
        "status": "refreshed",
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
    })

if __name__ == "__main__":
    print("Starting GreenCloudVPS Tokyo route monitor...")
    update_data()

    refresher = threading.Thread(target=background_updater, daemon=True)
    refresher.start()
    print(f"Background updater running (interval: {UPDATE_INTERVAL_SECONDS}s)")

    app.run(debug=True, host="0.0.0.0", port=5000, use_reloader=False)
