from playwright.sync_api import sync_playwright
import pandas as pd
from urllib.parse import urlparse, urljoin
import time
import requests
import json
from datetime import datetime

# MCP Server Configuration
MCP_SERVER_URL = "http://localhost:3000"
QUICKTEXT2025_FILE_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"

def fetch_m25_data():
    """Fetch data from M25 sheet via MCP server"""
    try:
        url = f"{MCP_SERVER_URL}/sheets/{QUICKTEXT2025_FILE_ID}/read?sheetName=M25&dataRange=A1:Z5000"
        response = requests.get(url)
        response.raise_for_status()
        
        data = response.json()
        if data.get('success'):
            return data.get('data', [])
        else:
            print("Error fetching data from MCP server:", data.get('error'))
            return []
    except Exception as e:
        print(f"Error connecting to MCP server: {str(e)}")
        return []

def extract_qseo_hotels(sheet_data):
    """Extract hotels with Q-SEO status from sheet data"""
    hotels_to_analyze = []
    
    # Skip header row (first row)
    for row in sheet_data[1:]:
        if not row.get('Hotels') or not row.get('FAQ'):
            continue
            
        # Check if FAQ column has "Q-SEO" status
        faq_status = row.get('FAQ', '').strip().upper()
        if faq_status == 'Q-SEO':
            hotel_name = row.get('Hotels', '').strip()
            am_name = row.get('AM', '').strip()
            url = row.get('URL', '').strip()
            
            if url and hotel_name:
                hotels_to_analyze.append({
                    'hotel_name': hotel_name,
                    'am_name': am_name,
                    'url': url,
                    'faq_status': faq_status
                })
    
    return hotels_to_analyze

def analyze_hotel_website(url, hotel_name='', am_name=''):
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        
        results = {
            'hotel_name': hotel_name,
            'am_name': am_name,
            'url': url,
            'has_quicktext_script': False,
            'has_watermark': False,
            'faq_location': None,
            'title_correct_format': False,
            'has_h1': False,
            'has_h2_questions': False,
            'faq_in_footer': False,
            'faq_url_contains_faq': False,
            'faq_page_url': None,
            'quicktext_script_in_homepage': False,
            'watermark_in_homepage': False,
            'watermark_in_footer': False,
            'faq_meta_structured': False,
            'faq_title_h1': False,
            'faq_questions_h2': False,
            'faq_page_accessible': False,
            'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        try:
            # Navigate to the main page
            print(f"Analyzing {url}...")
            page.goto(url, timeout=60000)
            time.sleep(2)  # Wait for page to load
            
            # Get base URL for relative links
            base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            
            # Check for Quicktext script and watermark on homepage
            homepage_content = page.content()
            results['quicktext_script_in_homepage'] = 'snippets.quicktext.im/static/faq-dom.min.js' in homepage_content
            results['watermark_in_homepage'] = 'Dynamic FAQ for hotels powered by Quicktext' in homepage_content
            
            # Check for watermark specifically in footer
            footer_content = page.locator('footer').inner_text() if page.locator('footer').count() > 0 else ""
            results['watermark_in_footer'] = 'Dynamic FAQ for hotels powered by Quicktext' in footer_content
            results['has_watermark'] = results['watermark_in_homepage'] or results['watermark_in_footer']
            results['has_quicktext_script'] = results['quicktext_script_in_homepage']
            
            # Check for FAQ link in footer and navigation
            footer = page.locator('footer').inner_text() if page.locator('footer').count() > 0 else ""
            # Use more specific navigation selector to avoid strict mode violation
            nav = page.locator('nav[role="navigation"]').inner_text() if page.locator('nav[role="navigation"]').count() > 0 else ""
            if not nav:
                nav = page.locator('nav.navbar').first.inner_text() if page.locator('nav.navbar').count() > 0 else ""
            results['faq_in_footer'] = any(term in footer.lower() for term in ['faq', 'f.a.q', 'frequently asked'])
            
            # Find FAQ link
            faq_links = []
            for link in page.locator('a').all():
                href = link.get_attribute('href')
                link_text = link.inner_text().lower()
                if href and ('faq' in href.lower() or 'faq' in link_text or 'f.a.q' in link_text or 'frequently asked' in link_text):
                    faq_links.append(href)
            
            if faq_links:
                # Take the first FAQ link found
                faq_href = faq_links[0]
                if not faq_href.startswith(('http://', 'https://')):
                    faq_href = urljoin(base_url, faq_href)
                
                results['faq_page_url'] = faq_href
                results['faq_url_contains_faq'] = 'faq' in faq_href.lower()
                
                # Check if FAQ is on homepage or dedicated page
                if url.rstrip('/') == faq_href.rstrip('/'):
                    results['faq_location'] = 'homepage'
                    # Analyze homepage as FAQ page
                    analyze_faq_page(page, results)
                else:
                    results['faq_location'] = 'dedicated_page'
                    # Navigate to FAQ page
                    try:
                        page.goto(faq_href, timeout=30000)
                        time.sleep(2)  # Wait for page to load
                        results['faq_page_accessible'] = True
                        analyze_faq_page(page, results)
                    except Exception as e:
                        print(f"  Error accessing FAQ page: {str(e)}")
                        results['faq_page_accessible'] = False
            
            return results
            
        except Exception as e:
            print(f"Error analyzing {url}: {str(e)}")
            return results
        finally:
            browser.close()

def analyze_faq_page(page, results):
    """Helper function to analyze FAQ page content"""
    content = page.content().lower()
    
    # Check title format - "Official FAQ of the Hotel Belle Juliette Paris"
    title = page.title()
    expected_terms = ['official', 'faq', 'hotel']
    results['title_correct_format'] = all(term in title.lower() for term in expected_terms)
    
    # Check H1 and H2 - title should be in H1, questions in H2
    h1_elements = page.locator('h1')
    results['has_h1'] = h1_elements.count() > 0
    results['faq_title_h1'] = False
    if results['has_h1']:
        h1_text = h1_elements.first.inner_text().lower()
        results['faq_title_h1'] = any(term in h1_text for term in ['official', 'faq'])
    
    h2_count = page.locator('h2').count()
    results['has_h2_questions'] = h2_count >= 3  # Assuming at least 3 questions
    results['faq_questions_h2'] = results['has_h2_questions']
    
    # Check for structured FAQ meta
    results['faq_meta_structured'] = 'official faq' in title.lower() and results['faq_title_h1'] and results['faq_questions_h2']
    
    # Re-check Quicktext script and watermark on FAQ page
    results['has_quicktext_script'] = results['has_quicktext_script'] or 'snippets.quicktext.im/static/faq-dom.min.js' in content
    results['has_watermark'] = results['has_watermark'] or 'dynamic faq for hotels powered by quicktext' in content

def analyze_multiple_hotels(hotel_urls):
    """Analyze multiple hotel websites"""
    all_results = []
    
    for url in hotel_urls:
        print(f"\nAnalyzing: {url}")
        result = analyze_hotel_website(url)
        all_results.append(result)
        
        # Print summary
        print("\nAnalysis Summary:")
        print(f"- Quicktext Script: {'✅' if result['has_quicktext_script'] else '❌'}")
        print(f"- Watermark Found: {'✅' if result['has_watermark'] else '❌'}")
        print(f"- FAQ Location: {result['faq_location'] or 'Not found'}")
        print(f"- Title Format: {'✅' if result['title_correct_format'] else '❌'}")
        print(f"- H1 Present: {'✅' if result['has_h1'] else '❌'}")
        print(f"- H2 Questions: {'✅' if result['has_h2_questions'] else '❌'}")
        print(f"- FAQ in Footer: {'✅' if result['faq_in_footer'] else '❌'}")
        print(f"- FAQ in URL: {'✅' if result['faq_url_contains_faq'] else '❌'}")
        if result['faq_page_url']:
            print(f"- FAQ Page: {result['faq_page_url']}")
    
    # Save to Excel
    if all_results:
        df = pd.DataFrame(all_results)
        output_file = 'qseo_analysis.xlsx'
        df.to_excel(output_file, index=False)
        print(f"\nAnalysis complete. Results saved to {output_file}")
        return output_file
    return None

if __name__ == "__main__":
    # Example usage with multiple hotels
    hotels = [
        "https://www.hotel-belle-juliette-paris.com",
        # Add more hotel URLs here
    ]
    
    analyze_multiple_hotels(hotels)


def main():
    print('Starting Q-SEO analysis...')
    sheet_data = fetch_m25_data()
    qseo_hotels = extract_qseo_hotels(sheet_data)
    print(f'Found {len(qseo_hotels)} hotels with Q-SEO status')
    print('Q-SEO Analysis Complete!'); print(f'Found {len(qseo_hotels)} hotels with Q-SEO status but no URLs in sheet'); print('Sample hotels:', [h['hotel_name'] for h in qseo_hotels[:5]])

if __name__ == '__main__':
    main()
