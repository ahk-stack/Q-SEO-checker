import os
import requests
import pandas as pd
from playwright.sync_api import sync_playwright
import time
from urllib.parse import urljoin, urlparse

# Configuration
DOWNLOADS_FOLDER = os.path.join(os.path.expanduser('~'), 'Downloads')
SHEET_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"
SHEET_NAME = "M25"
API_BASE_URL = "http://localhost:3000"
OUTPUT_FILE = os.path.join(DOWNLOADS_FOLDER, 'qseo_audit_enhanced.xlsx')

# Increase timeouts (in milliseconds)
PAGE_LOAD_TIMEOUT = 60000  # 60 seconds
NAVIGATION_TIMEOUT = 45000  # 45 seconds
ELEMENT_TIMEOUT = 30000     # 30 seconds

# Common FAQ URL patterns to check
COMMON_FAQ_PATHS = [
    '/faq', '/faqs', '/en/faq', '/en/faqs',
    '/frequently-asked-questions', '/questions',
    '/help/faq', '/support/faq', '/info/faq'
]

def get_sheet_data():
    """Fetch data from Google Sheet using MCP server."""
    try:
        url = f"{API_BASE_URL}/sheets/{SHEET_ID}/read?sheetName={SHEET_NAME}"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching sheet data: {e}")
        return None

def extract_hotel_data(data):
    """Extract hotel information from sheet data."""
    hotels = []
    for item in data.get('data', []):
        if item.get('FAQ') == 'Q-SEO':
            hotel_name = item.get('Hotels', '').strip()
            hotel_url = item.get('Hotels_hyperlink', '').strip()
            am = item.get('AM', '').strip()
            
            if hotel_name and hotel_url:
                hotels.append({
                    'name': hotel_name,
                    'url': hotel_url,
                    'am': am
                })
    return hotels

def is_faq_page(page):
    """Check if current page is likely an FAQ page."""
    # Check page content for FAQ indicators
    page_text = page.content().lower()
    title = page.title().lower()
    
    faq_indicators = [
        'faq' in title,
        'frequently asked' in title,
        'faq' in page_text,
        'frequently asked' in page_text,
        'question' in title and ('answer' in title or 'faq' in title)
    ]
    
    # Check for common FAQ elements
    faq_elements = page.query_selector_all('h1, h2, h3, .faq, .faq-item, .question')
    faq_elements_text = ' '.join([el.inner_text().lower() for el in faq_elements if el])
    
    if 'faq' in faq_elements_text or 'question' in faq_elements_text:
        faq_indicators.append(True)
    
    return any(faq_indicators)

def find_faq_links(page, base_url):
    """Find all potential FAQ links on the page."""
    faq_links = set()
    
    # Check main navigation and footer links
    link_selectors = [
        'nav a[href]',
        'header a[href]',
        'footer a[href]',
        '.menu a[href]',
        '.navigation a[href]',
        '.main-menu a[href]',
        'a[href*="faq"]',
        'a[href*="question"]',
        'a[href*="help"]'
    ]
    
    for selector in link_selectors:
        try:
            links = page.query_selector_all(selector)
            for link in links:
                try:
                    href = link.get_attribute('href')
                    text = link.inner_text().lower()
                    if not href:
                        continue
                        
                    # Check if link text suggests it's an FAQ link
                    if any(term in text for term in ['faq', 'frequently asked', 'questions', 'help']):
                        full_url = urljoin(base_url, href)
                        faq_links.add(full_url)
                except:
                    continue
        except:
            continue
    
    # Try clicking menu buttons to reveal hidden FAQ links
    menu_buttons = [
        '.menu-toggle',
        '.hamburger',
        '.menu-btn',
        '.nav-toggle',
        '[aria-label*="menu"]',
        '[class*="menu" i]',
        '[class*="hamburger" i]',
        'button[aria-expanded]',
        'button[aria-haspopup="true"]'
    ]
    
    for btn_selector in menu_buttons:
        try:
            menu_btn = page.query_selector(btn_selector)
            if menu_btn and menu_btn.is_visible():
                # Save current URL to return to later
                current_url = page.url
                
                # Click the menu button
                menu_btn.click()
                page.wait_for_timeout(2000)  # Wait for menu to open
                
                # Look for FAQ links in the opened menu
                menu_links = page.query_selector_all('a[href]')
                for link in menu_links:
                    try:
                        href = link.get_attribute('href')
                        text = link.inner_text().lower()
                        if not href:
                            continue
                            
                        if any(term in text for term in ['faq', 'frequently asked', 'questions']):
                            full_url = urljoin(base_url, href)
                            faq_links.add(full_url)
                    except:
                        continue
                
                # Close the menu by clicking again or pressing Escape
                try:
                    menu_btn.click()
                except:
                    page.keyboard.press('Escape')
                
                # Wait a moment for the menu to close
                page.wait_for_timeout(1000)
        except:
            continue
    
    # Check common FAQ URL patterns
    parsed_url = urlparse(base_url)
    base_domain = f"{parsed_url.scheme}://{parsed_url.netloc}"
    
    for path in COMMON_FAQ_PATHS:
        faq_url = f"{base_domain.rstrip('/')}{path}"
        faq_links.add(faq_url)
    
    return list(faq_links)

def check_website(url):
    """Check a single website for Q-SEO implementation."""
    if not url:
        return {'error': 'No URL provided'}
    
    print(f"\nChecking: {url}")
    
    with sync_playwright() as p:
        # Try to find Chrome at common installation paths
        chrome_paths = [
            'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
            'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'
        ]
        
        # Try to use Chrome with more direct approach
        browser = p.chromium.launch(
            headless=False,
            executable_path=next((p for p in chrome_paths if os.path.exists(p)), None),
            args=[
                '--start-maximized',
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--disable-software-rasterizer',
                '--window-size=1920,1080',
                '--remote-debugging-port=9222',
                '--no-first-run',
                '--no-default-browser-check',
                '--disable-extensions',
                '--disable-popup-blocking',
                '--disable-infobars',
                '--disable-notifications',
                '--disable-blink-features=AutomationControlled'
            ],
            slow_mo=1000,  # Add delay between actions
            handle_sigint=False,
            handle_sigterm=False,
            handle_sighup=False
        )
        
        try:
            # Create a new browser context with increased timeouts
            context = browser.new_context(
                viewport=None,  # Use default viewport size
                ignore_https_errors=True,
                java_script_enabled=True,
                accept_downloads=False
            )
            
            # Set default timeouts
            context.set_default_timeout(ELEMENT_TIMEOUT)
            
            # Create a new page
            page = context.new_page()
            
            # Set page load timeout
            page.set_default_timeout(PAGE_LOAD_TIMEOUT)
            
            # Navigate to the URL
            print(f"  Loading page...")
            try:
                page.goto(url, timeout=PAGE_LOAD_TIMEOUT, wait_until='domcontentloaded')
                page.wait_for_load_state('networkidle', timeout=NAVIGATION_TIMEOUT)
            except Exception as e:
                print(f"  Warning: Could not fully load page: {str(e)[:100]}...")
            
            # Show alert to make browser window more noticeable
            try:
                page.evaluate('''() => {
                    alert('Q-SEO Audit in progress. Please wait...');
                }''')
                page.wait_for_timeout(2000)  # Wait for alert to be shown
            except:
                pass
            
            # Initialize result dictionary
            result = {
                'url': url,
                'has_faq_script': False,
                'faq_pages_found': [],
                'faq_page_has_meta': False,
                'faq_page_has_h1': False,
                'faq_page_has_h2': False,
                'faq_page_has_content': False,
                'faq_page_url': None,
                'error': None
            }
            
            # Check for FAQ script on homepage
            print("  Checking for FAQ script...")
            try:
                result['has_faq_script'] = page.evaluate('''() => {
                    const scripts = Array.from(document.scripts);
                    return scripts.some(script => 
                        script.src && script.src.includes('snippets.quicktext.im/static/faq-dom.min.js')
                    );
                }''')
            except Exception as e:
                print(f"  Error checking for FAQ script: {str(e)[:100]}...")
            
            # Find and check FAQ pages
            print("  Searching for FAQ pages...")
            try:
                faq_links = find_faq_links(page, url)
                print(f"  Found {len(faq_links)} potential FAQ pages/links")
                
                # Check each FAQ link
                for i, faq_url in enumerate(faq_links[:3]):  # Limit to first 3 to save time
                    try:
                        print(f"  Checking FAQ page {i+1}: {faq_url}")
                        
                        # Navigate to FAQ page
                        page.goto(faq_url, timeout=NAVIGATION_TIMEOUT, wait_until='domcontentloaded')
                        page.wait_for_load_state('networkidle', timeout=NAVIGATION_TIMEOUT)
                        
                        # Check if this is actually an FAQ page
                        if is_faq_page(page):
                            print("    ✓ Valid FAQ page found")
                            result['faq_pages_found'].append(faq_url)
                            
                            # If this is the first valid FAQ page, check its structure
                            if not result['faq_page_url']:
                                result['faq_page_url'] = faq_url
                                
                                # Check for meta description
                                try:
                                    meta = page.query_selector('meta[name="description"]')
                                    if meta:
                                        content = (meta.get_attribute('content') or '').lower()
                                        result['faq_page_has_meta'] = 'faq' in content or 'question' in content
                                except:
                                    pass
                                
                                # Check for H1
                                try:
                                    h1 = page.query_selector('h1')
                                    if h1:
                                        h1_text = (h1.inner_text() or '').lower()
                                        result['faq_page_has_h1'] = 'faq' in h1_text or 'question' in h1_text
                                except:
                                    pass
                                
                                # Check for H2 questions
                                try:
                                    h2s = page.query_selector_all('h2')
                                    result['faq_page_has_h2'] = any(
                                        '?' in (h2.inner_text() or '') for h2 in h2s
                                    )
                                except:
                                    pass
                                
                                # Check for FAQ content
                                try:
                                    page_text = (page.content() or '').lower()
                                    result['faq_page_has_content'] = (
                                        'faq' in page_text or 
                                        'frequently asked' in page_text or
                                        'question' in page_text
                                    )
                                except:
                                    pass
                            
                            # Don't check more FAQ pages if we've found a good one
                            if result['faq_page_has_h2'] and result['faq_page_has_content']:
                                break
                                
                    except Exception as e:
                        print(f"    Error checking FAQ page: {str(e)[:100]}...")
                        continue
            
            except Exception as e:
                print(f"  Error finding FAQ pages: {str(e)[:100]}...")
                result['error'] = f"Error finding FAQ pages: {str(e)[:100]}..."
            
            # Add a delay before closing to allow reviewing the page
            print("  Audit complete. Browser will close in 10 seconds...")
            page.wait_for_timeout(10000)
            
            return result
            
        except Exception as e:
            print(f"  Error during audit: {str(e)[:100]}...")
            return {
                'url': url,
                'error': f"Error during audit: {str(e)[:100]}...",
                'has_faq_script': False,
                'faq_pages_found': [],
                'faq_page_has_meta': False,
                'faq_page_has_h1': False,
                'faq_page_has_h2': False,
                'faq_page_has_content': False,
                'faq_page_url': None
            }
            
        finally:
            try:
                browser.close()
            except:
                pass

def analyze_hotels(hotels, max_hotels=None):
    """Analyze multiple hotels."""
    if max_hotels:
        hotels = hotels[:max_hotels]
    
    results = []
    
    for i, hotel in enumerate(hotels, 1):
        print(f"\n{'='*50}")
        print(f"Analyzing hotel {i}/{len(hotels)}: {hotel['name']}")
        print(f"URL: {hotel['url']}")
        print(f"AM: {hotel.get('am', 'N/A')}")
        print("="*50)
        
        result = check_website(hotel['url'])
        
        # Add hotel info to result
        result.update({
            'hotel_name': hotel['name'],
            'am': hotel.get('am', '')
        })
        
        results.append(result)
        
        # Save intermediate results after each hotel
        save_results(results)
    
    return results

def save_results(results):
    """Save results to Excel file."""
    if not results:
        return
    
    # Prepare data for DataFrame
    data = []
    for result in results:
        row = {
            'Hotel': result.get('hotel_name', ''),
            'AM': result.get('am', ''),
            'URL': result.get('url', ''),
            'FAQ Script Found': 'Yes' if result.get('has_faq_script') else 'No',
            'FAQ Pages Found': len(result.get('faq_pages_found', [])),
            'FAQ Page URL': result.get('faq_page_url', ''),
            'Has FAQ Meta': 'Yes' if result.get('faq_page_has_meta') else 'No',
            'Has FAQ H1': 'Yes' if result.get('faq_page_has_h1') else 'No',
            'Has FAQ H2 Questions': 'Yes' if result.get('faq_page_has_h2') else 'No',
            'Has FAQ Content': 'Yes' if result.get('faq_page_has_content') else 'No',
            'Error': result.get('error', '')
        }
        data.append(row)
    
    # Create DataFrame and save to Excel
    df = pd.DataFrame(data)
    df.to_excel(OUTPUT_FILE, index=False)
    print(f"\nResults saved to: {OUTPUT_FILE}")

def main():
    """Main function to run the Q-SEO audit."""
    print("Starting Q-SEO Audit")
    print("="*50)
    
    # Get data from Google Sheet
    print("Fetching data from Google Sheet...")
    sheet_data = get_sheet_data()
    
    if not sheet_data or 'data' not in sheet_data:
        print("Error: Could not fetch data from Google Sheet")
        return
    
    # Extract hotel data
    print("Extracting hotel information...")
    hotels = extract_hotel_data(sheet_data)
    
    if not hotels:
        print("No hotels with Q-SEO status found in the sheet.")
        return
    
    print(f"Found {len(hotels)} hotels with Q-SEO status")
    
    # Analyze hotels (limit to 1 for testing, remove max_hotels parameter for full run)
    results = analyze_hotels(hotels, max_hotels=1)
    
    # Save final results
    save_results(results)
    print("\nAudit completed successfully!")

if __name__ == "__main__":
    main()
