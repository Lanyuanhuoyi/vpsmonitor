#!/usr/bin/env python3
"""
GreenCloudVPS Stock Checker
Retrieves stock quantity for BudgetKVMJPVF-2 from the budget KVM sale page.
"""

import requests
from bs4 import BeautifulSoup
import re
import sys
from urllib.parse import urljoin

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
            elements = soup.find_all(text=re.compile(pattern, re.IGNORECASE))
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
                
                # Look for price patterns
                price_patterns = [
                    r'\$(\d+\.?\d*)\s*USD',
                    r'\$(\d+\.?\d*)',
                    r'(\d+\.?\d*)\s*USD',
                    r'Price:\s*\$?(\d+\.?\d*)',
                ]
                
                for pattern in price_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        price_info.extend([f"${match} USD" if not match.startswith('$') else match for match in matches])
                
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
        
        # Look for the specific product and nearby stock info
        product_index = all_text.lower().find(product_name.lower())
        if product_index != -1:
            # Extract text around the product name (500 chars before and after)
            start = max(0, product_index - 500)
            end = min(len(all_text), product_index + 500)
            context = all_text[start:end]
            
            print(f"Found product context: {context[:200]}...")
            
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
            
            # Search for price patterns in the context
            price_patterns = [
                r'\$(\d+\.?\d*)\s*USD',
                r'\$(\d+\.?\d*)',
                r'(\d+\.?\d*)\s*USD',
                r'Price:\s*\$?(\d+\.?\d*)',
            ]
            
            for pattern in price_patterns:
                matches = re.findall(pattern, context, re.IGNORECASE)
                if matches:
                    price_info.extend([f"${match} USD" if not match.startswith('$') else match for match in matches])
            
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
        
        return {
            'product_name': product_name,
            'stock': unique_stock_info[0] if unique_stock_info else 'Not found',
            'price': unique_price_info[0] if unique_price_info else 'Not found',
            'billing_cycle': unique_billing_info[0] if unique_billing_info else 'Not found',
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

def main():
    url = "https://greencloudvps.com/billing/store/budget-kvm-sale"
    products = [
        "BudgetKVMJPVF-2",
        "BudgetKVMJP-2 (Softbank)"
    ]
    
    print("GreenCloudVPS Stock Checker")
    print("=" * 40)
    
    for product_name in products:
        print(f"\nChecking product: {product_name}")
        print("-" * 50)
        result = get_product_info(url, product_name)
        
        if result['status'] == 'success':
            print(f"📦 Product: {result['product_name']}")
            print(f"📊 Stock: {result['stock']} Available" if result['stock'] != 'Not found' else f"📊 Stock: {result['stock']}")
            print(f"💰 Price: {result['price']}")
            print(f"📅 Billing: {result['billing_cycle']}")
        else:
            print(f"❌ Error: {result.get('error', 'Unknown error')}")
        print()

if __name__ == "__main__":
    main()
