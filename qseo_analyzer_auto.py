import asyncio
from playwright.async_api import async_playwright
import pandas as pd
import requests
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
from datetime import datetime

# MCP Server Configuration
MCP_SERVER_URL = "http://localhost:3000"
QUICKTEXT2025_FILE_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"

# Constants
QUICKTEXT_SCRIPT_URL = "https://snippets.quicktext.im/static/faq-dom.min.js"
WATERMARK_TEXT = "Dynamic FAQ for hotels powered by Quicktext"

def fetch_m25_data():
    """Fetch data from M25 sheet using MCP server"""
    try:
        url = f"{MCP_SERVER_URL}/sheets/{QUICKTEXT2025_FILE_ID}/read"
        params = {
            'sheetName': 'M25',
            'dataRange': 'A1:Z5000'  # Adjust range as needed
        }
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json().get('data', [])
    except Exception as e:
        print(f"Error fetching M25 data: {e}")
        return []

def extract_qseo_hotels(data):
    """Extract hotels with Q-SEO status and their URLs from the data"""
    qseo_hotels = []
    
    for row in data:
        # Check if FAQ status is Q-SEO
        if row.get('FAQ', '').strip().upper() == 'Q-SEO':
            hotel_name = row.get('Hotels', '').strip()
            am_name = row.get('AM', '').strip()
            
            # Get URL from hyperlink if available, otherwise from cell value
            hotel_url = row.get('Hotels_hyperlink', '')
            if not hotel_url and 'http' in str(row.get('Hotels', '')):
                hotel_url = row.get('Hotels', '').strip()
            
            if hotel_name and hotel_url:
                # Clean up the URL
                hotel_url = hotel_url.split('"')[0]  # In case there's extra text after the URL
                if not hotel_url.startswith(('http://', 'https://')):
                    hotel_url = f'https://{hotel_url}'
                
                qseo_hotels.append({
                    'hotel_name': hotel_name,
                    'am_name': am_name,
                    'url': hotel_url,
                    'faq_status': 'Q-SEO'
                })
    
    return qseo_hotels

async def analyze_hotel_website(url, hotel_name, am_name):
    """Analyze a single hotel website for Q-SEO implementation"""
    results = {
        'hotel_name': hotel_name,
        'am_name': am_name,
        'url': url,
        'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'quicktext_script_in_homepage': False,
        'has_watermark': False,
        'faq_page_url': '',
        'faq_page_title_ok': False,
        'faq_page_h1_ok': False,
        'faq_page_has_questions': False,
        'faq_page_has_quicktext': False,
        'faq_page_has_watermark': False,
        'faq_page_has_structured_data': False,
        'faq_link_in_footer': False,
        'analysis_notes': ''
    }
    
    async with async_playwright() as p:
        try:
            # Launch browser
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            # Navigate to homepage
            print(f"Analyzing {url}...")
            await page.goto(url, timeout=60000)
            
            # Check for Quicktext script in homepage
            scripts = await page.query_selector_all('script[src]')
            for script in scripts:
                src = await script.get_attribute('src')
                if src and 'quicktext' in src.lower():
                    results['quicktext_script_in_homepage'] = True
                    break
            
            # Check for watermark in homepage
            content = await page.content()
            if WATERMARK_TEXT.lower() in content.lower():
                results['has_watermark'] = True
            
            # Look for FAQ link in navigation and footer
            faq_links = await page.query_selector_all('a[href*="faq" i], a:has-text("FAQ")')
            faq_urls = []
            
            for link in faq_links:
                href = await link.get_attribute('href')
                if href:
                    # Convert relative URLs to absolute
                    absolute_url = urljoin(url, href)
                    faq_urls.append(absolute_url)
            
            # If we found FAQ links, analyze the first one
            if faq_urls:
                results['faq_page_url'] = faq_urls[0]
                await analyze_faq_page(page, faq_urls[0], results)
            
            # Check for FAQ link in footer
            footer = await page.query_selector('footer, .footer, #footer')
            if footer:
                footer_links = await footer.query_selector_all('a[href*="faq" i], a:has-text("FAQ")')
                if footer_links:
                    results['faq_link_in_footer'] = True
            
            await browser.close()
            
        except Exception as e:
            print(f"Error analyzing {url}: {e}")
            results['analysis_notes'] = f"Error: {str(e)[:200]}"
            if 'browser' in locals():
                await browser.close()
    
    return results

async def analyze_faq_page(page, faq_url, results):
    """Analyze the FAQ page for best practices"""
    try:
        await page.goto(faq_url, timeout=60000)
        await page.wait_for_load_state('networkidle')
        
        # Get page title and check format
        title = await page.title()
        results['faq_page_title_ok'] = 'faq' in title.lower() and any(word in title.lower() for word in ['hotel', results['hotel_name'].lower()])
        
        # Check for H1 tag
        h1_elements = await page.query_selector_all('h1')
        for h1 in h1_elements:
            h1_text = await h1.text_content()
            if 'faq' in h1_text.lower():
                results['faq_page_h1_ok'] = True
                break
        
        # Check for H2 tags (questions)
        h2_elements = await page.query_selector_all('h2')
        results['faq_page_has_questions'] = len(h2_elements) > 0
        
        # Check for Quicktext script and watermark in FAQ page
        content = await page.content()
        results['faq_page_has_quicktext'] = QUICKTEXT_SCRIPT_URL in content
        results['faq_page_has_watermark'] = WATERMARK_TEXT.lower() in content.lower()
        
        # Check for FAQ structured data
        scripts = await page.query_selector_all('script[type="application/ld+json"]')
        for script in scripts:
            try:
                json_text = await script.text_content()
                if '"@type": "FAQPage"' in json_text or '"@type":"FAQPage"' in json_text:
                    results['faq_page_has_structured_data'] = True
                    break
            except:
                continue
                
    except Exception as e:
        print(f"Error analyzing FAQ page {faq_url}: {e}")
        results['analysis_notes'] += f" | FAQ Page Error: {str(e)[:150]}"

async def analyze_multiple_hotels(hotels):
    """Analyze multiple hotels asynchronously"""
    tasks = []
    for hotel in hotels:
        url = hotel.get('url')
        if url:
            task = asyncio.create_task(analyze_hotel_website(
                url, 
                hotel.get('hotel_name', 'Unknown'), 
                hotel.get('am_name', '')
            ))
            tasks.append(task)
    
    # Run all tasks concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter out any exceptions
    valid_results = [r for r in results if isinstance(r, dict)]
    
    # Save results to Excel
    if valid_results:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f'qseo_analysis_results_{timestamp}.xlsx'
        df = pd.DataFrame(valid_results)
        
        # Reorder columns for better readability
        columns = [
            'hotel_name', 'am_name', 'url', 'analysis_timestamp',
            'quicktext_script_in_homepage', 'has_watermark',
            'faq_page_url', 'faq_page_title_ok', 'faq_page_h1_ok',
            'faq_page_has_questions', 'faq_page_has_quicktext',
            'faq_page_has_watermark', 'faq_page_has_structured_data',
            'faq_link_in_footer', 'analysis_notes'
        ]
        df = df[columns]
        
        # Rename columns for better readability
        column_names = {
            'hotel_name': 'Hotel Name',
            'am_name': 'AM Name',
            'url': 'Website URL',
            'analysis_timestamp': 'Analysis Timestamp',
            'quicktext_script_in_homepage': 'Quicktext Script Found',
            'has_watermark': 'Watermark Found',
            'faq_page_url': 'FAQ Page URL',
            'faq_page_title_ok': 'FAQ Title OK',
            'faq_page_h1_ok': 'FAQ H1 OK',
            'faq_page_has_questions': 'Has Questions (H2)',
            'faq_page_has_quicktext': 'FAQ Has Quicktext',
            'faq_page_has_watermark': 'FAQ Has Watermark',
            'faq_page_has_structured_data': 'Has Structured Data',
            'faq_link_in_footer': 'FAQ Link in Footer',
            'analysis_notes': 'Notes'
        }
        df = df.rename(columns=column_names)
        
        df.to_excel(output_file, index=False)
        print(f"\nAnalysis complete! Results saved to {output_file}")
        return output_file
    
    return None

async def main():
    """Main function to run Q-SEO analysis"""
    print("Starting Q-SEO analysis...")
    
    # Fetch data from M25 sheet
    print("Fetching data from M25 sheet...")
    sheet_data = fetch_m25_data()
    
    if not sheet_data:
        print("Error: Could not fetch data from M25 sheet")
        return
    
    # Extract Q-SEO hotels with URLs
    print("Processing Q-SEO hotels...")
    qseo_hotels = extract_qseo_hotels(sheet_data)
    
    if not qseo_hotels:
        print("No Q-SEO hotels found or no valid URLs available.")
        return
    
    print(f"Found {len(qseo_hotels)} Q-SEO hotels with valid URLs")
    
    # Analyze hotels in batches to avoid timeouts
    batch_size = 5  # Adjust based on your needs
    all_results = []
    
    for i in range(0, len(qseo_hotels), batch_size):
        batch = qseo_hotels[i:i + batch_size]
        print(f"\nAnalyzing batch {i//batch_size + 1}/{(len(qseo_hotels)-1)//batch_size + 1}...")
        
        # Run the async analysis
        batch_results = await analyze_multiple_hotels(batch)
        if batch_results:
            all_results.extend(batch_results)
        
        # Add a small delay between batches
        if i + batch_size < len(qseo_hotels):
            print("Waiting before next batch...")
            await asyncio.sleep(5)
    
    print("\nQ-SEO analysis completed!")

if __name__ == "__main__":
    asyncio.run(main())
