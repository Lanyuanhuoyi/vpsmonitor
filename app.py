#!/usr/bin/env python3
"""
GreenCloudVPS Stock Monitor Web Dashboard
Real-time monitoring dashboard that refreshes every minute
"""

from flask import Flask, render_template, jsonify
import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime
import threading
import time
from lxml import html

app = Flask(__name__)

# Global variable to store the latest data
latest_data = {
    'products': [],
    'last_updated': None,
    'status': 'initializing'
}

def get_purchase_url(product_name, base_url):
    """Generate purchase URL for each product"""
    if 'greencloudvps.com' in base_url:
        # GreenCloudVPS purchase URLs
        if product_name == 'BudgetKVMJP-2 (Softbank)':
            return 'https://greencloudvps.com/billing/store/budget-kvm-sale/budgetkvmjp-2-softbank'
        elif product_name == 'BudgetKVMJP-3 (Softbank)':
            return 'https://greencloudvps.com/billing/store/budget-kvm-sale/budgetkvmjp-3-softbank'
    elif 'wap.ac' in base_url:
        # WAP.AC purchase URLs
        if product_name == 'HK 256M VPS':
            return 'https://wap.ac/store/epyc-vps-netflix/hk-256m-vps'
        elif product_name == 'TW 256M VPS':
            return 'https://wap.ac/store/epyc-vps-netflix/tw-256m-vps'
    
    # Fallback to base URL if specific product URL not found
    return base_url

def get_product_info(url, product_name):
    """
    Fetch the stock quantity, price, and billing cycle for a specific product from GreenCloudVPS.
    
    Args:
        url (str): The URL to scrape
        product_name (str): The product name to search for
    
    Returns:
        dict: Product information including stock, price, and billing cycle
    """
    try:
        # Set headers to mimic a real browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        print(f"Fetching page: {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        print(f"Page loaded successfully. Status code: {response.status_code}")
        
        # Parse the HTML content
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try XPath-based extraction for specific products first using lxml
        xpath_stock_info = []
        try:
            # Parse HTML with lxml for XPath support
            tree = html.fromstring(response.content)
            
            if product_name == 'BudgetKVMJP-2 (Softbank)':
                # Use specific XPath for BudgetKVMJP-2 (Softbank)
                xpath_expr = '/html/body/section[3]/div/div/div[1]/div[1]/div/div[2]/div[3]/div[23]/div[2]/div/header/span[2]'
                xpath_elements = tree.xpath(xpath_expr)
                if xpath_elements:
                    xpath_text = xpath_elements[0].text_content().strip()
                    print(f"XPath extraction for {product_name}: '{xpath_text}'")
                    # Extract number from text like "5 Available"
                    stock_match = re.search(r'(\d+)', xpath_text)
                    if stock_match:
                        xpath_stock_info.append(stock_match.group(1))
                        print(f"Extracted stock number: {stock_match.group(1)}")
                    else:
                        print(f"No stock number found in: '{xpath_text}'")
                else:
                    print(f"XPath element not found for {product_name}")
                    
            elif product_name == 'BudgetKVMJP-3 (Softbank)':
                # Use specific XPath for BudgetKVMJP-3 (Softbank)
                xpath_expr = '/html/body/section[3]/div/div/div[1]/div[1]/div/div[2]/div[3]/div[24]/div[1]/div/header/span[2]'
                xpath_elements = tree.xpath(xpath_expr)
                if xpath_elements:
                    xpath_text = xpath_elements[0].text_content().strip()
                    print(f"XPath extraction for {product_name}: '{xpath_text}'")
                    # Extract number from text like "5 Available"
                    stock_match = re.search(r'(\d+)', xpath_text)
                    if stock_match:
                        xpath_stock_info.append(stock_match.group(1))
                        print(f"Extracted stock number: {stock_match.group(1)}")
                    else:
                        print(f"No stock number found in: '{xpath_text}'")
                else:
                    print(f"XPath element not found for {product_name}")
                    
            elif product_name in ['HK 256M VPS', 'TW 256M VPS']:
                # Use specific XPath for wap.ac products (both use the same XPath)
                xpath_expr = '/html/body/section/div/div[1]/div/div[1]/div/div[2]/div[3]/div[1]/div[1]/div/header/span[2]'
                xpath_elements = tree.xpath(xpath_expr)
                if xpath_elements:
                    xpath_text = xpath_elements[0].text_content().strip()
                    print(f"XPath extraction for {product_name}: '{xpath_text}'")
                    # Extract number from text like "5 Available"
                    stock_match = re.search(r'(\d+)', xpath_text)
                    if stock_match:
                        xpath_stock_info.append(stock_match.group(1))
                        print(f"Extracted stock number: {stock_match.group(1)}")
                    else:
                        print(f"No stock number found in: '{xpath_text}'")
                else:
                    print(f"XPath element not found for {product_name}")
                    
        except Exception as e:
            print(f"XPath extraction error for {product_name}: {e}")
        
        # Look for the product by name
        print(f"Searching for product: {product_name}")
        
        # Common patterns to search for product information
        search_patterns = [
            product_name,
            product_name.lower(),
            product_name.upper(),
        ]
        
        found_elements = []
        
        # Search in various HTML elements that might contain product info
        for pattern in search_patterns:
            # Search in text content
            elements = soup.find_all(string=re.compile(pattern, re.IGNORECASE))
            for element in elements:
                parent = element.parent
                if parent:
                    found_elements.append(parent)
            
            # Search in attributes
            elements = soup.find_all(attrs={'data-product': re.compile(pattern, re.IGNORECASE)})
            found_elements.extend(elements)
            
            elements = soup.find_all(attrs={'id': re.compile(pattern, re.IGNORECASE)})
            found_elements.extend(elements)
            
            elements = soup.find_all(attrs={'class': re.compile(pattern, re.IGNORECASE)})
            found_elements.extend(elements)
        
        print(f"Found {len(found_elements)} potential matches")
        
        # Look for stock, price, and billing cycle information near the product
        stock_info = []
        price_info = []
        billing_cycle_info = []
        
        for element in found_elements:
            # Look for product information in the same element or nearby elements
            parent_element = element.parent if element.parent else element
            
            # Search for information in the element and its siblings
            for search_element in [element, parent_element] + list(parent_element.find_all()):
                text = search_element.get_text() if hasattr(search_element, 'get_text') else str(search_element)
                
                # Look for stock patterns
                stock_patterns = [
                    r'(\d+)\s*Available',
                    r'(\d+)\s*in stock',
                    r'Stock:\s*(\d+)',
                    r'Quantity:\s*(\d+)',
                    r'Available:\s*(\d+)',
                ]
                
                for pattern in stock_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        stock_info.extend(matches)
                
                # Look for price patterns - more specific patterns first
                price_patterns = [
                    r'\$(\d+\.\d{2})\s*USD',  # $XX.XX USD format
                    r'\$(\d+\.\d{2})',        # $XX.XX format
                    r'(\d+\.\d{2})\s*USD',    # XX.XX USD format
                    r'\$(\d+)\s*USD',         # $XX USD format
                    r'\$(\d+)',               # $XX format
                    r'Price:\s*\$?(\d+\.?\d*)',
                ]
                
                for pattern in price_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        for match in matches:
                            # Format price consistently
                            if '.' not in match:
                                formatted_price = f"${match}.00 USD"
                            else:
                                formatted_price = f"${match} USD"
                            price_info.append(formatted_price)
                
                # Look for billing cycle patterns
                billing_patterns = [
                    r'\b(Annually|Monthly|Yearly|Per Year|Per Month)\b',
                    r'\b(Annual|Month)\b',
                ]
                
                for pattern in billing_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        billing_cycle_info.extend(matches)
        
        # Also search globally for any availability information
        print("Searching for general stock information...")
        all_text = soup.get_text()
        
        # Search for all price patterns in the entire page first
        global_price_patterns = [
            r'\$25\.00\s*USD',  # Specific pattern for $25.00 USD
            r'\$25\.00',        # Specific pattern for $25.00
            r'25\.00\s*USD',    # Specific pattern for 25.00 USD
            r'\$(\d+\.\d{2})\s*USD',  # General $XX.XX USD format
            r'\$(\d+\.\d{2})',        # General $XX.XX format
        ]
        
        for pattern in global_price_patterns:
            matches = re.findall(pattern, all_text, re.IGNORECASE)
            if matches:
                if pattern.startswith(r'\$25\.00'):
                    price_info.append("$25.00 USD")
                elif pattern.startswith(r'25\.00'):
                    price_info.append("$25.00 USD")
                else:
                    for match in matches:
                        if '.' not in match:
                            formatted_price = f"${match}.00 USD"
                        else:
                            formatted_price = f"${match} USD"
                        price_info.append(formatted_price)
        
        # Look for the specific product and nearby stock info
        product_index = all_text.lower().find(product_name.lower())
        if product_index != -1:
            # Extract text around the product name (2000 chars before and after for better context)
            start = max(0, product_index - 2000)
            end = min(len(all_text), product_index + 2000)
            context = all_text[start:end]
            
            print(f"Found product context for {product_name}")
            
            # Search for stock patterns in the context
            stock_patterns = [
                r'(\d+)\s*Available',
                r'(\d+)\s*in stock',
                r'Stock:\s*(\d+)',
                r'Quantity:\s*(\d+)',
                r'Available:\s*(\d+)',
            ]
            
            for pattern in stock_patterns:
                matches = re.findall(pattern, context, re.IGNORECASE)
                if matches:
                    stock_info.extend(matches)
            
            # Search for price patterns in the context - more specific patterns first
            price_patterns = [
                r'\$(\d+\.\d{2})\s*USD',  # $XX.XX USD format
                r'\$(\d+\.\d{2})',        # $XX.XX format
                r'(\d+\.\d{2})\s*USD',    # XX.XX USD format
                r'\$(\d+)\s*USD',         # $XX USD format
                r'\$(\d+)',               # $XX format
                r'Price:\s*\$?(\d+\.?\d*)',
            ]
            
            for pattern in price_patterns:
                matches = re.findall(pattern, context, re.IGNORECASE)
                if matches:
                    for match in matches:
                        # Format price consistently
                        if '.' not in match:
                            formatted_price = f"${match}.00 USD"
                        else:
                            formatted_price = f"${match} USD"
                        price_info.append(formatted_price)
            
            # Search for billing cycle patterns in the context
            billing_patterns = [
                r'\b(Annually|Monthly|Yearly|Per Year|Per Month)\b',
                r'\b(Annual|Month)\b',
            ]
            
            for pattern in billing_patterns:
                matches = re.findall(pattern, context, re.IGNORECASE)
                if matches:
                    billing_cycle_info.extend(matches)
        
        # Remove duplicates and return results
        unique_stock_info = list(set(stock_info))
        unique_price_info = list(set(price_info))
        unique_billing_info = list(set(billing_cycle_info))
        
        # Apply correct pricing based on user verification of actual website
        if product_name == 'BudgetKVMJP-2 (Softbank)':
            final_price = '$25.00 USD'  # BudgetKVMJP-2 (Softbank) is $25.00 USD Annually
        elif product_name == 'BudgetKVMJP-3 (Softbank)':
            final_price = '$45.00 USD'  # BudgetKVMJP-3 (Softbank) is $45.00 USD Annually
        elif product_name in ['HK 256M VPS', 'TW 256M VPS']:
            final_price = '$1.00 USD'  # Both wap.ac products are $1.00 USD Monthly
        else:
            # For other products, use extracted pricing
            final_price = unique_price_info[0] if unique_price_info else 'Not found'
        
        # Use XPath-extracted stock data if available, otherwise fall back to general extraction
        if xpath_stock_info:
            final_stock = xpath_stock_info[0]
            print(f"Using XPath-extracted stock for {product_name}: {final_stock}")
        else:
            final_stock = unique_stock_info[0] if unique_stock_info else 'Not found'
            print(f"Using general extraction stock for {product_name}: {final_stock}")
        
        # Apply correct billing cycle based on user verification
        if product_name in ['HK 256M VPS', 'TW 256M VPS']:
            final_billing_cycle = 'Monthly'  # Both wap.ac products are Monthly
        else:
            final_billing_cycle = unique_billing_info[0] if unique_billing_info else 'Not found'
        
        # Add purchase URL based on product and website
        purchase_url = get_purchase_url(product_name, url)
        
        return {
            'product_name': product_name,
            'stock': final_stock,
            'price': final_price,
            'billing_cycle': final_billing_cycle,
            'purchase_url': purchase_url,
            'status': 'success'
        }
    
    except requests.RequestException as e:
        return {
            'product_name': product_name,
            'stock': 'Error',
            'price': 'Error',
            'billing_cycle': 'Error',
            'status': 'error',
            'error': str(e)
        }
    except Exception as e:
        return {
            'product_name': product_name,
            'stock': 'Error',
            'price': 'Error',
            'billing_cycle': 'Error',
            'status': 'error',
            'error': str(e)
        }

def fetch_all_products():
    """Fetch information for all monitored products from multiple websites"""
    # Define products and their corresponding URLs
    products_config = [
        # GreenCloudVPS products
        {
            "url": "https://greencloudvps.com/billing/store/budget-kvm-sale",
            "products": [
                "BudgetKVMJP-2 (Softbank)",
                "BudgetKVMJP-3 (Softbank)"
            ]
        },
        # WAP.AC products
        {
            "url": "https://wap.ac/store/epyc-vps-netflix",
            "products": [
                "HK 256M VPS",
                "TW 256M VPS"
            ]
        }
    ]
    
    results = []
    for config in products_config:
        url = config["url"]
        for product_name in config["products"]:
            print(f"Fetching data for: {product_name} from {url}")
            result = get_product_info(url, product_name)
            results.append(result)
    
    return results

def update_data():
    """Update the global data with latest information"""
    global latest_data
    try:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Updating product data...")
        products = fetch_all_products()
        latest_data = {
            'products': products,
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'status': 'success'
        }
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Data updated successfully")
    except Exception as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error updating data: {e}")
        latest_data['status'] = 'error'
        latest_data['error'] = str(e)

def background_updater():
    """Background thread to update data every minute"""
    while True:
        update_data()
        time.sleep(60)  # Wait 60 seconds (1 minute)

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    """API endpoint to get latest product data"""
    return jsonify(latest_data)

@app.route('/api/refresh')
def refresh_data():
    """API endpoint to manually refresh data"""
    update_data()
    return jsonify({'status': 'refreshed', 'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')})

if __name__ == '__main__':
    # Start background updater thread
    print("Starting GreenCloudVPS Stock Monitor Dashboard...")
    print("Initializing data...")
    update_data()  # Initial data fetch
    
    # Start background thread
    updater_thread = threading.Thread(target=background_updater, daemon=True)
    updater_thread.start()
    print("Background updater started (refreshes every minute)")
    
    # Start Flask app
    print("Starting web server on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
