import os
import requests
import pandas as pd
from playwright.sync_api import sync_playwright
import openpyxl
from openpyxl.styles import PatternFill

DOWNLOADS_FOLDER = os.path.join(os.path.expanduser('~'), 'Downloads')
SHEET_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"
SHEET_NAME = "M25"
API_BASE_URL = "http://localhost:3000"
OUTPUT_FILE = os.path.join(DOWNLOADS_FOLDER, 'qseo_audit_report.xlsx')

def get_sheet_data():
    try:
        url = f"{API_BASE_URL}/sheets/{SHEET_ID}/read?sheetName={SHEET_NAME}"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error: {e}")
        return None

def extract_hotel_data(data):
    hotels = []
    for item in data.get('data', []):
        if item.get('FAQ') == 'Q-SEO':
            hotels.append({
                'name': item.get('Hotels', ''),
                'url': item.get('Hotels_hyperlink', ''),
                'am': item.get('AM', '')
            })
    return hotels

def check_website(url):
    if not url:
        return {'error': 'No URL', 'has_faq_script': False}
    
    print(f"Opening browser for: {url}")
    with sync_playwright() as p:
        browser = None
        try:
            # Launch browser in non-headless mode - you will see it!
            browser = p.firefox.launch(
                headless=False,
                slow_mo=2000,  # Slower actions
                args=[
                    '--start-maximized',
                    '--no-sandbox'
                ]
            )
            page = browser.new_page()
            page.goto(url, timeout=30000)
            
            # Show alert to make browser visible
            page.evaluate("alert('Browser is open! Analyzing Q-SEO on this website.')")
            
            # Wait a bit so you can see the page
            page.wait_for_timeout(10000)  # 10 seconds
            
            # Check for FAQ script
            has_faq_script = page.evaluate('''() => {
                const scripts = document.querySelectorAll('script[src]');
                return Array.from(scripts).some(s => 
                    s.src.includes('snippets.quicktext.im/static/faq-dom.min.js')
                );
            }''')
            
            # Check if FAQ page
            is_faq_page = 'faq' in url.lower() or 'faq' in page.title().lower()
            
            # Check footer
            footer = page.query_selector('footer') or page.query_selector('.footer')
            has_faq_in_footer = False
            has_faq_footer_link = False
            
            if footer:
                has_faq_in_footer = 'faq' in footer.inner_text().lower()
                links = footer.query_selector_all('a[href]')
                has_faq_footer_link = any('faq' in l.get_attribute('href').lower() 
                                         for l in links if l.get_attribute('href'))
            
            # Check FAQ page structure
            has_faq_meta = False
            has_faq_h1 = False
            has_faq_h2 = False
            
            if is_faq_page:
                meta = page.query_selector('meta[name="description"]')
                if meta:
                    has_faq_meta = 'faq' in (meta.get_attribute('content') or '').lower()
                
                h1 = page.query_selector('h1')
                if h1:
                    has_faq_h1 = 'faq' in h1.inner_text().lower()
                
                h2s = page.query_selector_all('h2')
                has_faq_h2 = any('faq' in h2.inner_text().lower() 
                                for h2 in h2s)
            
            # Wait a bit more before closing
            page.wait_for_timeout(5000)  # 5 seconds
            
            # Add manual pause to see the browser
            input("Press Enter to close the browser...")
            
            return {
                'has_faq_script': has_faq_script,
                'is_faq_page': is_faq_page,
                'has_faq_in_footer': has_faq_in_footer,
                'has_faq_meta': has_faq_meta,
                'has_faq_h1': has_faq_h1,
                'has_faq_h2': has_faq_h2,
                'has_faq_footer_link': has_faq_footer_link,
                'error': None
            }
        except Exception as e:
            return {
                'error': str(e),
                'has_faq_script': False,
                'is_faq_page': False,
                'has_faq_in_footer': False,
                'has_faq_meta': False,
                'has_faq_h1': False,
                'has_faq_h2': False,
                'has_faq_footer_link': False
            }
        finally:
            if browser:
                browser.close()

def analyze_hotels(hotels, max_hotels=None):
    results = []
    if max_hotels:
        hotels = hotels[:max_hotels]
    
    for i, hotel in enumerate(hotels, 1):
        print(f"\nAnalyzing {i}/{len(hotels)}: {hotel['name']}")
        result = {
            'Hotel': hotel['name'],
            'AM': hotel.get('am', ''),
            'URL': hotel.get('url', '')
        }
        
        check_result = check_website(hotel.get('url'))
        result.update({
            'FAQ Script Installed': '✅' if check_result['has_faq_script'] else '❌',
            'FAQ Page Found': '✅' if check_result['is_faq_page'] else '❌',
            'FAQ in Footer': '✅' if check_result['has_faq_in_footer'] else '❌',
            'FAQ Meta Description': '✅' if check_result['has_faq_meta'] else '❌',
            'FAQ H1 Title': '✅' if check_result['has_faq_h1'] else '❌',
            'FAQ H2 Questions': '✅' if check_result['has_faq_h2'] else '❌',
            'FAQ Footer Link': '✅' if check_result['has_faq_footer_link'] else '❌'
        })
        
        if check_result.get('error'):
            result['Error'] = check_result['error']
        
        results.append(result)
    
    return results

def generate_excel_report(results, filename):
    if not results:
        print("No results")
        return
    
    df = pd.DataFrame(results)
    writer = pd.ExcelWriter(filename, engine='openpyxl')
    df.to_excel(writer, index=False, sheet_name='Q-SEO Audit')
    
    workbook = writer.book
    worksheet = writer.sheets['Q-SEO Audit']
    
    # Apply formatting
    red_fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
    green_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
    
    for row in worksheet.iter_rows(min_row=2, max_row=len(df)+1, min_col=4, max_col=10):
        for cell in row:
            if cell.value == '✅':
                cell.fill = green_fill
            elif cell.value == '❌':
                cell.fill = red_fill
    
    workbook.save(filename)
    print(f"Report saved: {filename}")

def main():
    print("Starting Q-SEO Analyzer with browser visibility...")
    
    sheet_data = get_sheet_data()
    if not sheet_data:
        print("Error fetching data")
        return
    
    hotels = extract_hotel_data(sheet_data)
    print(f"Found {len(hotels)} Q-SEO hotels")
    
    if not hotels:
        print("No Q-SEO hotels found")
        return
    
    # Analyze first 3 hotels for testing
    results = analyze_hotels(hotels, max_hotels=3)
    
    generate_excel_report(results, OUTPUT_FILE)
    print(f"\nDone! Report saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
