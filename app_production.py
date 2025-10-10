#!/usr/bin/env python3
"""
Production version of VPS Monitor Dashboard
Optimized for deployment on Debian server
"""

import os
import sys
import logging
from datetime import datetime
import threading
import time
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, jsonify
from lxml import html
import re

# Configure logging for production
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/vpsmonitor/vps_detect/app.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Global variable to store the latest data
latest_data = {
    'products': [],
    'last_updated': 'Never',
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
    Fetch the stock quantity, price, and billing cycle for a specific product.
    """
    try:
        logger.info(f"Fetching data for: {product_name} from {url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        logger.info(f"Fetching page: {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        logger.info(f"Page loaded successfully. Status code: {response.status_code}")
        
        # Parse with BeautifulSoup for general extraction
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # XPath extraction using lxml for precise stock data
        xpath_stock_info = []
        try:
            tree = html.fromstring(response.content)
            
            if product_name == 'BudgetKVMJP-2 (Softbank)':
                # Use specific XPath for BudgetKVMJP-2 (Softbank)
                xpath_expr = '/html/body/section[3]/div/div/div[1]/div[1]/div/div[2]/div[3]/div[23]/div[1]/div/header/span[2]'
                xpath_elements = tree.xpath(xpath_expr)
                if xpath_elements:
                    xpath_text = xpath_elements[0].text_content().strip()
                    logger.info(f"XPath extraction for {product_name}: '{xpath_text}'")
                    # Extract number from text like "5 Available"
                    stock_match = re.search(r'(\d+)', xpath_text)
                    if stock_match:
                        xpath_stock_info.append(stock_match.group(1))
                        logger.info(f"Extracted stock number: {stock_match.group(1)}")
                    else:
                        logger.info(f"No stock number found in: '{xpath_text}'")
                else:
                    logger.info(f"XPath element not found for {product_name}")
                    
            elif product_name == 'BudgetKVMJP-3 (Softbank)':
                # Use specific XPath for BudgetKVMJP-3 (Softbank)
                xpath_expr = '/html/body/section[3]/div/div/div[1]/div[1]/div/div[2]/div[3]/div[24]/div[1]/div/header/span[2]'
                xpath_elements = tree.xpath(xpath_expr)
                if xpath_elements:
                    xpath_text = xpath_elements[0].text_content().strip()
                    logger.info(f"XPath extraction for {product_name}: '{xpath_text}'")
                    # Extract number from text like "5 Available"
                    stock_match = re.search(r'(\d+)', xpath_text)
                    if stock_match:
                        xpath_stock_info.append(stock_match.group(1))
                        logger.info(f"Extracted stock number: {stock_match.group(1)}")
                    else:
                        logger.info(f"No stock number found in: '{xpath_text}'")
                else:
                    logger.info(f"XPath element not found for {product_name}")
                    
            elif product_name in ['HK 256M VPS', 'TW 256M VPS']:
                # Use specific XPath for wap.ac products (both use the same XPath)
                xpath_expr = '/html/body/section/div/div[1]/div/div[1]/div/div[2]/div[3]/div[1]/div[1]/div/header/span[2]'
                xpath_elements = tree.xpath(xpath_expr)
                if xpath_elements:
                    xpath_text = xpath_elements[0].text_content().strip()
                    logger.info(f"XPath extraction for {product_name}: '{xpath_text}'")
                    # Extract number from text like "5 Available"
                    stock_match = re.search(r'(\d+)', xpath_text)
                    if stock_match:
                        xpath_stock_info.append(stock_match.group(1))
                        logger.info(f"Extracted stock number: {stock_match.group(1)}")
                    else:
                        logger.info(f"No stock number found in: '{xpath_text}'")
                else:
                    logger.info(f"XPath element not found for {product_name}")
                    
        except Exception as e:
            logger.error(f"XPath extraction error for {product_name}: {e}")
        
        # Search for product-specific information
        logger.info(f"Searching for product: {product_name}")
        product_sections = soup.find_all(['div', 'section'], string=re.compile(re.escape(product_name), re.IGNORECASE))
        
        if not product_sections:
            # Try partial matching
            product_sections = soup.find_all(['div', 'section'], string=re.compile(product_name.split()[0], re.IGNORECASE))
        
        logger.info(f"Found {len(product_sections)} potential matches")
        
        # Extract stock information
        stock_info = []
        price_info = []
        billing_info = []
        
        # Global context search for stock, price, and billing information
        page_text = soup.get_text()
        
        # Stock patterns
        stock_patterns = [
            r'(\d+)\s*Available',
            r'(\d+)\s*可用',
            r'(\d+)\s*in stock',
            r'Stock:\s*(\d+)',
            r'库存:\s*(\d+)'
        ]
        
        for pattern in stock_patterns:
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            stock_info.extend(matches)
        
        # Price patterns
        price_patterns = [
            r'\$(\d+\.?\d*)\s*USD',
            r'\$(\d+\.?\d*)',
            r'(\d+\.?\d*)\s*USD',
            r'Price:\s*\$(\d+\.?\d*)'
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            for match in matches:
                price_info.append(f"${match} USD")
        
        # Billing cycle patterns
        billing_patterns = [
            r'\b(Monthly|Annually|Yearly|Per Month|Per Year)\b',
            r'\b(每月|每年|月付|年付)\b'
        ]
        
        for pattern in billing_patterns:
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            billing_info.extend(matches)
        
        logger.info(f"Found product context for {product_name}")
        
        # Remove duplicates and filter relevant information
        unique_stock_info = list(set(stock_info))
        unique_price_info = list(set(price_info))
        unique_billing_info = list(set(billing_info))
        
        # Determine final stock value
        if xpath_stock_info:
            final_stock = xpath_stock_info[0]
            logger.info(f"Using XPath-extracted stock for {product_name}: {final_stock}")
        else:
            final_stock = unique_stock_info[0] if unique_stock_info else 'Not found'
            logger.info(f"Using general extraction stock for {product_name}: {final_stock}")
        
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
        logger.error(f"Request error for {product_name}: {e}")
        return {
            'product_name': product_name,
            'stock': 'Error',
            'price': 'Error',
            'billing_cycle': 'Error',
            'purchase_url': url,
            'status': 'error',
            'error': str(e)
        }
    except Exception as e:
        logger.error(f"Unexpected error for {product_name}: {e}")
        return {
            'product_name': product_name,
            'stock': 'Error',
            'price': 'Error',
            'billing_cycle': 'Error',
            'purchase_url': url,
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
            logger.info(f"Fetching data for: {product_name} from {url}")
            result = get_product_info(url, product_name)
            results.append(result)
    
    return results

def update_data():
    """Update the global data with latest product information"""
    global latest_data
    try:
        logger.info("[{}] Updating product data...".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        products = fetch_all_products()
        latest_data = {
            'products': products,
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'status': 'success'
        }
        logger.info("Data updated successfully")
    except Exception as e:
        logger.error(f"Error updating data: {e}")
        latest_data['status'] = 'error'
        latest_data['error'] = str(e)

def background_updater():
    """Background thread to update data every minute"""
    while True:
        try:
            time.sleep(60)  # Wait 60 seconds
            update_data()
        except Exception as e:
            logger.error(f"Background updater error: {e}")
            time.sleep(60)  # Wait before retrying

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    """API endpoint to get latest product data"""
    return jsonify(latest_data)

@app.route('/api/refresh', methods=['POST'])
def refresh_data():
    """API endpoint to manually refresh data"""
    update_data()
    return jsonify({'status': 'refreshed', 'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')})

@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'last_updated': latest_data.get('last_updated', 'Never'),
        'products_count': len(latest_data.get('products', []))
    })

if __name__ == '__main__':
    # Start background updater thread
    logger.info("Starting VPS Stock Monitor Dashboard...")
    logger.info("Initializing data...")
    update_data()  # Initial data fetch
    
    # Start background thread
    updater_thread = threading.Thread(target=background_updater, daemon=True)
    updater_thread.start()
    logger.info("Background updater started (refreshes every minute)")
    
    # Start Flask app in production mode
    logger.info("Starting web server...")
    app.run(debug=False, host='127.0.0.1', port=5000, use_reloader=False)
