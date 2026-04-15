from playwright.sync_api import sync_playwright
import pandas as pd
from urllib.parse import urlparse, urljoin
import time
import requests
import json
from datetime import datetime
import re

# Import the enhanced analysis functions from our fixed analyzer
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from qseo_analyzer_fixed_v2 import (
    validate_faq_url_exists,
    comprehensive_faq_search,
    find_hidden_faq_content,
    find_faq_links_improved,
    check_footer_for_faq,
    analyze_headings_improved,
    validate_title_format_improved,
    check_has_faq_content_on_page,
    analyze_faq_page_improved
)

# Google Sheets API Configuration
GOOGLE_SHEET_ID = "1pRWnDxdNZ0mMYfHwICU6DwnEk5ymykY8qVgvgamp65o"
SHEET_GID = "1103093326"
MCP_SERVER_URL = "http://localhost:3000"

def fetch_sheet_data():
    """Fetch data from the specified Google Sheet via MCP server"""
    try:
        # Try to use MCP server first
        url = f"{MCP_SERVER_URL}/sheets/{GOOGLE_SHEET_ID}/read?gid={SHEET_GID}&dataRange=A1:Z5000"
        response = requests.get(url)
        response.raise_for_status()
        
        data = response.json()
        if data.get('success'):
            return data.get('data', [])
        else:
            print("Error fetching data from MCP server:", data.get('error'))
            return None
    except Exception as e:
        print(f"Error connecting to MCP server: {str(e)}")
        print("You may need to start the MCP server or use manual data entry")
        return None

def extract_urls_from_sheet(sheet_data):
    """Extract URLs from column C (index 2) of the sheet"""
    urls_to_analyze = []
    
    if not sheet_data:
        print("No data received from sheet")
        return []
    
    print(f"Processing {len(sheet_data)} rows from Google Sheet...")
    
    for i, row in enumerate(sheet_data, 1):
        if not isinstance(row, dict):
            continue
        
        try:
            # Get URL from column C (third column, index 2)
            url = None
            if len(row) > 2:  # Check if column C exists
                url_cell = list(row.values())[2] if isinstance(row, dict) else None
                if url_cell:
                    url = str(url_cell).strip()
            
            # Also try to find by common column names
            if not url:
                for key, value in row.items():
                    if 'url' in str(key).lower() or 'website' in str(key).lower() or 'link' in str(key).lower():
                        url = str(value).strip()
                        break
            
            # Clean and validate URL
            if url and url.lower().startswith('http'):
                # Extract hotel name from other columns for better reporting
                hotel_name = f"Hotel {i}"  # Default
                for key, value in row.items():
                    if any(term in str(key).lower() for term in ['hotel', 'name', 'property']):
                        if value and str(value).strip():
                            hotel_name = str(value).strip()
                            break
                
                urls_to_analyze.append({
                    'hotel_name': hotel_name,
                    'url': url,
                    'row_number': i
                })
                print(f"Found URL: {hotel_name} - {url}")
            elif url:
                print(f"Skipping invalid URL in row {i}: {url}")
                
        except Exception as e:
            print(f"Error processing row {i}: {str(e)}")
            continue
    
    print(f"\nFound {len(urls_to_analyze)} valid URLs to analyze")
    return urls_to_analyze

def analyze_hotel_website_enhanced(url, hotel_name=''):
    """Enhanced analysis using our improved Q-SEO checker"""
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        results = {
            'hotel_name': hotel_name,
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
            'faq_page_accessible': False,
            'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'error': None,
            'h1_count': 0,
            'h2_count': 0,
            'faq_question_count': 0
        }
        
        try:
            # Navigate to the main page
            print(f"  Analyzing {url}...")
            page.goto(url, timeout=60000)
            time.sleep(3)
            
            # Get base URL for relative links
            base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            
            # Check for Quicktext script and watermark on homepage
            homepage_content = page.content()
            results['has_quicktext_script'] = 'snippets.quicktext.im/static/faq-dom.min.js' in homepage_content
            results['has_watermark'] = 'Dynamic FAQ for hotels powered by Quicktext' in homepage_content
            
            # Improved footer FAQ detection
            results['faq_in_footer'] = check_footer_for_faq(page)
            
            # Enhanced FAQ detection with comprehensive search
            faq_links = find_faq_links_improved(page, base_url)
            
            if faq_links:
                # Take the first valid FAQ link found
                faq_href = faq_links[0]
                results['faq_page_url'] = faq_href
                results['faq_url_contains_faq'] = 'faq' in faq_href.lower()
                
                # Improved FAQ location detection
                current_url = page.url
                if current_url.rstrip('/') == faq_href.rstrip('/'):
                    # FAQ is on current page
                    results['faq_location'] = 'homepage'
                    analyze_faq_page_improved(page, results)
                else:
                    # FAQ is on a separate page
                    results['faq_location'] = 'dedicated_page'
                    try:
                        page.goto(faq_href, timeout=30000)
                        time.sleep(2)
                        results['faq_page_accessible'] = True
                        
                        # Check if FAQ content is actually present on this page
                        if check_has_faq_content_on_page(page):
                            analyze_faq_page_improved(page, results)
                        else:
                            # Try to find hidden FAQ content
                            if find_hidden_faq_content(page):
                                analyze_faq_page_improved(page, results)
                            else:
                                results['faq_location'] = 'no_content_found'
                                print(f"    FAQ page found but no FAQ content detected for {hotel_name}")
                                
                    except Exception as e:
                        print(f"    Error accessing FAQ page: {str(e)}")
                        results['faq_page_accessible'] = False
                        results['error'] = f"FAQ page not accessible: {str(e)}"
            else:
                # Enhanced check for FAQ content on current page
                if check_has_faq_content_on_page(page):
                    results['faq_location'] = 'homepage'
                    analyze_faq_page_improved(page, results)
                elif find_hidden_faq_content(page):
                    # Found hidden FAQ content
                    results['faq_location'] = 'homepage_hidden'
                    analyze_faq_page_improved(page, results)
                    print(f"    Found hidden FAQ content on homepage for {hotel_name}")
                else:
                    results['faq_location'] = 'not_found'
                    print(f"    No FAQ link or content found for {hotel_name}")
                    
                    # Additional check: try common FAQ URL patterns
                    common_faq_patterns = [
                        '/faq', '/faqs', '/questions', '/help', '/support',
                        '/info', '/information', '/guest-services', '/concierge'
                    ]
                    
                    for pattern in common_faq_patterns:
                        test_url = urljoin(base_url, pattern)
                        if validate_faq_url_exists(test_url, page):
                            try:
                                page.goto(test_url, timeout=15000)
                                time.sleep(1)
                                if check_has_faq_content_on_page(page) or find_hidden_faq_content(page):
                                    results['faq_location'] = 'dedicated_page'
                                    results['faq_page_url'] = test_url
                                    results['faq_url_contains_faq'] = 'faq' in test_url.lower()
                                    results['faq_page_accessible'] = True
                                    analyze_faq_page_improved(page, results)
                                    print(f"    Found FAQ content at common URL: {test_url}")
                                    break
                            except:
                                continue
            
            return results
            
        except Exception as e:
            print(f"    Error analyzing {url}: {str(e)}")
            results['error'] = str(e)
            return results
        finally:
            browser.close()

def analyze_custom_sheet():
    """Main function to analyze URLs from the custom Google Sheet"""
    print("Fetching URLs from Google Sheet...")
    
    # Fetch data from Google Sheet
    sheet_data = fetch_sheet_data()
    if not sheet_data:
        print("Failed to fetch data from Google Sheet")
        print("Please ensure:")
        print("1. MCP server is running on localhost:3000")
        print("2. Google Sheet is publicly accessible or properly configured")
        return
    
    # Extract URLs from column C
    urls = extract_urls_from_sheet(sheet_data)
    if not urls:
        print("No valid URLs found in column C")
        return
    
    print(f"\nStarting enhanced Q-SEO analysis of {len(urls)} websites...\n")
    
    all_results = []
    output_file = f"qseo_custom_sheet_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    try:
        for i, url_data in enumerate(urls, 1):
            try:
                print(f"[{i}/{len(urls)}] Analyzing: {url_data['hotel_name']}")
                result = analyze_hotel_website_enhanced(
                    url_data['url'], 
                    url_data['hotel_name']
                )
                result.update({
                    'row_number': url_data['row_number'],
                    'hotel_name': url_data['hotel_name'],
                    'url': url_data['url']
                })
                all_results.append(result)
                
                # Print summary for each hotel
                print("  Results:")
                print(f"    - Quicktext Script: {'[YES]' if result['has_quicktext_script'] else '[NO]'}")
                print(f"    - Watermark Found: {'[YES]' if result['has_watermark'] else '[NO]'}")
                print(f"    - FAQ Location: {result['faq_location'] or 'Not found'}")
                print(f"    - Title Format: {'[YES]' if result['title_correct_format'] else '[NO]'}")
                print(f"    - H1 Present: {'[YES]' if result['has_h1'] else '[NO]'} ({result.get('h1_count', 0)} found)")
                print(f"    - H2 Questions: {'[YES]' if result['has_h2_questions'] else '[NO]'} ({result.get('faq_question_count', 0)} questions)")
                print(f"    - FAQ in Footer: {'[YES]' if result['faq_in_footer'] else '[NO]'}")
                print(f"    - FAQ in URL: {'[YES]' if result['faq_url_contains_faq'] else '[NO]'}")
                if result.get('faq_page_url'):
                    print(f"    - FAQ Page: {result['faq_page_url']}")
                if result.get('error'):
                    print(f"    - Error: {result['error']}")
                print()
                
                # Save results after each hotel to prevent data loss
                if i % 5 == 0 or i == len(urls):
                    df = pd.DataFrame(all_results)
                    df.to_excel(output_file, index=False)
                
                # Small delay between requests to be respectful
                time.sleep(2)
                
            except Exception as e:
                print(f"Error analyzing {url_data.get('hotel_name', 'Unknown')}: {str(e)}")
                # Save partial results on error
                if all_results:
                    df = pd.DataFrame(all_results)
                    df.to_excel(output_file, index=False)
                continue
        
        # Final save with all results
        df = pd.DataFrame(all_results)
        df.to_excel(output_file, index=False)
        print(f"\nAnalysis complete. Results saved to {output_file}")
        
        # Print summary statistics
        if all_results:
            total_hotels = len(all_results)
            compliant_hotels = sum(1 for r in all_results if all([
                r.get('has_quicktext_script', False),
                r.get('has_watermark', False),
                r.get('title_correct_format', False),
                r.get('has_h1', False),
                r.get('has_h2_questions', False),
                r.get('faq_in_footer', False),
                r.get('faq_url_contains_faq', False)
            ]))
            
            print("\n=== SUMMARY ===")
            print(f"Total websites analyzed: {total_hotels}")
            print(f"Fully compliant websites: {compliant_hotels}")
            print(f"Compliance rate: {(compliant_hotels/max(1, total_hotels))*100:.1f}%")
        
        return all_results
        
    except KeyboardInterrupt:
        print("\nAnalysis interrupted by user. Saving current results...")
        if all_results:
            df = pd.DataFrame(all_results)
            df.to_excel(output_file, index=False)
            print(f"Partial results saved to {output_file}")
        return all_results

if __name__ == "__main__":
    analyze_custom_sheet()
