from playwright.sync_api import sync_playwright
import pandas as pd
from urllib.parse import urlparse, urljoin
import time
import requests
import json
from datetime import datetime
import re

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

def extract_url_from_hyperlink(hotel_cell, row_data=None):
    """Extract URL from various possible formats in hotel cell"""
    # First check if there's a _hyperlink field in the row data
    if row_data and isinstance(row_data, dict):
        for key in row_data.keys():
            if key.endswith('_hyperlink') and row_data[key]:
                url = str(row_data[key]).strip()
                if url.startswith(('http://', 'https://')):
                    return url
    
    if not hotel_cell:
        return None
    
    cell_str = str(hotel_cell).strip()
    
    # Case 1: Standard Google Sheets HYPERLINK function
    if 'HYPERLINK' in cell_str.upper():
        # Try to extract URL from HYPERLINK("URL", "Display Text") format
        match = re.search(r'HYPERLINK\(["\']([^"\']+)["\']', cell_str, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    # Case 2: Direct URL in the cell
    url_match = re.search(r'https?://[^\s\"]+', cell_str)
    if url_match:
        return url_match.group(0).strip()
    
    # Case 3: URL in a dictionary format (common in some sheet exports)
    if 'http' in cell_str and ('{' in cell_str or '}' in cell_str):
        # Try to extract URL from dictionary-like format
        match = re.search(r'"(https?://[^\"]+)"', cell_str)
        if match:
            return match.group(1).strip()
    
    # Case 4: Check if the cell is just a plain URL
    if cell_str.startswith(('http://', 'https://')):
        return cell_str
    
    # Case 5: Check if there's a URL in the cell text
    urls = re.findall(r'https?://[^\s\"]+', cell_str)
    if urls:
        return urls[0].strip()
    
    return None

def clean_hotel_name(hotel_cell, row_data=None):
    """Extract clean hotel name from cell content"""
    if not hotel_cell:
        # Try to get hotel name from other columns if available
        if row_data and isinstance(row_data, dict):
            for col in ['Hotel', 'Name', 'Property']:
                if col in row_data and row_data[col]:
                    return str(row_data[col]).strip()
        return "Unnamed Hotel"
    
    cell_str = str(hotel_cell).strip()
    
    # Case 1: Standard Google Sheets HYPERLINK format
    if 'HYPERLINK' in cell_str.upper():
        # Extract display text from HYPERLINK("URL", "Display Text")
        parts = re.split(r'["\']\s*,\s*["\']', cell_str)
        if len(parts) > 1:
            name = parts[1].strip('"\'').strip()
            if name and name.lower() not in ['click here', 'website', 'link', 'visit']:
                return name
    
    # Case 2: If it's just a URL, extract domain name
    if re.match(r'https?://', cell_str):
        try:
            parsed = urlparse(cell_str)
            domain = parsed.netloc.replace('www.', '').split('.')[0]
            return domain.replace('-', ' ').title()
        except:
            pass
    
    # Case 3: If it's a dictionary format
    if '{' in cell_str and '}' in cell_str and 'http' in cell_str:
        # Try to extract name from dictionary format
        name_match = re.search(r'"name"\s*:\s*"([^"]+)"', cell_str)
        if name_match:
            return name_match.group(1).strip()
    
    # Case 4: If it's a simple string, clean it up
    clean_name = cell_str.split('\n')[0].strip()  # Take first line if multi-line
    clean_name = re.sub(r'\s+', ' ', clean_name)  # Remove extra spaces
    
    # Remove common prefixes/suffixes
    clean_name = re.sub(r'^(Hotel|Hostel|Resort|Inn|Lodge|Motel|Villa|Hostal|Pousada|Pension|Boutique|Le|La|Les|The)\s+', '', clean_name, flags=re.IGNORECASE)
    clean_name = re.sub(r'\s+(Hotel|Hostel|Resort|Inn|Lodge|Motel|Villa|Hostal|Pousada|Pension|Boutique)$', '', clean_name, flags=re.IGNORECASE)
    
    return clean_name.strip() or "Unnamed Hotel"

def extract_qseo_hotels(sheet_data):
    """Extract hotels with Q-SEO status from sheet data"""
    hotels_to_analyze = []
    
    if not sheet_data:
        print("No data received from sheet")
        return []
    
    print(f"Processing {len(sheet_data)} rows from M25 sheet...")
    
    # Find relevant columns (case-insensitive)
    columns = {}
    if sheet_data and len(sheet_data) > 0:
        for col in sheet_data[0].keys():
            col_lower = str(col).lower().strip()
            if 'faq' in col_lower and not col_lower.endswith('_bgcolor'):
                columns['faq'] = col
            elif ('hotel' in col_lower or 'name' in col_lower) and not col_lower.endswith('_bgcolor'):
                columns['hotel'] = col
            elif ('am' in col_lower or 'account manager' in col_lower) and not col_lower.endswith('_bgcolor'):
                columns['am'] = col
            elif ('url' in col_lower or 'website' in col_lower or 'link' in col_lower) and not col_lower.endswith('_bgcolor'):
                columns['url'] = col
    
    # If we couldn't find FAQ column, try to find it by content in first few rows
    if 'faq' not in columns:
        print("Could not identify FAQ column by name, trying to find by content...")
        for col in sheet_data[0].keys():
            if str(col).endswith('_bgcolor'):
                continue
            for i in range(1, min(20, len(sheet_data))):
                cell_value = str(sheet_data[i].get(col, '')).upper()
                if 'Q' in cell_value and 'SEO' in cell_value:
                    columns['faq'] = col
                    print(f"Found FAQ column by content: {col}")
                    break
            if 'faq' in columns:
                break
    
    if 'faq' not in columns:
        print("Warning: No FAQ column found in the sheet data")
        print("Available columns:", [col for col in (sheet_data[0].keys() if sheet_data else []) if not str(col).endswith('_bgcolor')])
        return []
    
    # If we don't have a hotel column, try to find one
    if 'hotel' not in columns:
        for col in sheet_data[0].keys():
            if str(col).endswith('_bgcolor'):
                continue
            if any(term in str(col).lower() for term in ['hotel', 'name', 'property']):
                columns['hotel'] = col
                break
    
    print(f"Using columns: {', '.join([f'{k}: {v}' for k, v in columns.items()])}")
    
    # Process each row
    for i, row in enumerate(sheet_data, 1):  # Include header row in case first row is header
        if not isinstance(row, dict):
            continue
        
        try:
            # Skip rows where FAQ is empty or doesn't contain Q-SEO
            faq_status = str(row.get(columns['faq'], '')).strip().upper()
            if not faq_status or 'Q' not in faq_status or 'SEO' not in faq_status:
                continue
                
            # Get hotel name from the best available column
            hotel_cell = ''
            if 'hotel' in columns:
                hotel_cell = row.get(columns['hotel'], '')
            
            # Get AM name if available
            am_name = ''
            if 'am' in columns:
                am_name = str(row.get(columns['am'], '')).strip()
            
            # Try to get URL from URL column first, then from hotel cell, then from _hyperlink field
            url = None
            if 'url' in columns:
                url = extract_url_from_hyperlink(row.get(columns['url'], ''), row)
            
            if not url:
                url = extract_url_from_hyperlink(hotel_cell, row)
                
            # If we still don't have a URL, try to find any URL in the row
            if not url and isinstance(row, dict):
                for key, value in row.items():
                    if key.endswith('_bgcolor') or not value:
                        continue
                    potential_url = extract_url_from_hyperlink(str(value), row)
                    if potential_url:
                        url = potential_url
                        break
            
            # Clean hotel name
            hotel_name = clean_hotel_name(hotel_cell, row)
            
            # If we have a URL but no hotel name, try to get it from the URL
            if url and (not hotel_name or hotel_name == 'Unnamed Hotel'):
                try:
                    parsed = urlparse(url)
                    domain = parsed.netloc.replace('www.', '').split('.')[0]
                    hotel_name = domain.replace('-', ' ').title()
                except:
                    pass
            
            # If we still don't have a name, try to get it from other columns
            if not hotel_name or hotel_name == 'Unnamed Hotel':
                for col_name, col_value in row.items():
                    if str(col_name).endswith('_bgcolor') or not col_value:
                        continue
                    if len(str(col_value).strip()) > 3 and 'http' not in str(col_value):
                        hotel_name = str(col_value).strip()
                        break
            
            if url and hotel_name and hotel_name != 'Unnamed Hotel':
                hotels_to_analyze.append({
                    'hotel_name': hotel_name,
                    'am_name': am_name,
                    'url': url,
                    'faq_status': faq_status,
                    'row_number': i
                })
                print(f"Found Q-SEO hotel: {hotel_name} - {url}")
            else:
                print(f"Skipping row {i}: Could not extract complete information. "
                      f"Hotel: {hotel_name}, URL: {url if url else 'Missing'}")
                print(f"Row data: {row}")
        except Exception as e:
            print(f"Error processing row {i}: {str(e)}")
            print(f"Row data: {row}")
    
    print(f"\nFound {len(hotels_to_analyze)} Q-SEO hotels to analyze")
    return hotels_to_analyze

def analyze_hotel_website(url, hotel_name='', am_name=''):
    """Analyze a single hotel website for Q-SEO compliance"""
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True)  # Run headless for batch processing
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
            'faq_page_accessible': False,
            'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'error': None
        }
        
        try:
            # Navigate to the main page
            print(f"  Analyzing {url}...")
            page.goto(url, timeout=60000)
            time.sleep(3)  # Wait for page to load
            
            # Get base URL for relative links
            base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            
            # Check for Quicktext script and watermark on homepage
            homepage_content = page.content()
            results['has_quicktext_script'] = 'snippets.quicktext.im/static/faq-dom.min.js' in homepage_content
            results['has_watermark'] = 'Dynamic FAQ for hotels powered by Quicktext' in homepage_content
            
            # Check for FAQ link in footer
            try:
                footer_content = page.locator('footer').inner_text() if page.locator('footer').count() > 0 else ""
                results['faq_in_footer'] = any(term in footer_content.lower() for term in ['faq', 'f.a.q', 'frequently asked'])
            except:
                results['faq_in_footer'] = False
            
            # Find FAQ link
            faq_links = []
            try:
                for link in page.locator('a').all():
                    href = link.get_attribute('href')
                    link_text = link.inner_text().lower() if link.inner_text() else ""
                    if href and ('faq' in href.lower() or 'faq' in link_text or 'f.a.q' in link_text or 'frequently asked' in link_text):
                        faq_links.append(href)
            except Exception as e:
                print(f"    Error finding FAQ links: {str(e)}")
            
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
                        print(f"    Error accessing FAQ page: {str(e)}")
                        results['faq_page_accessible'] = False
                        results['error'] = f"FAQ page not accessible: {str(e)}"
            else:
                results['faq_location'] = 'not_found'
                print(f"    No FAQ link found for {hotel_name}")
            
            return results
            
        except Exception as e:
            print(f"    Error analyzing {url}: {str(e)}")
            results['error'] = str(e)
            return results
        finally:
            browser.close()

def analyze_faq_page(page, results):
    """Helper function to analyze FAQ page content"""
    try:
        content = page.content().lower()
        
        # Check title format - should contain "official", "faq", and "hotel"
        title = page.title()
        expected_terms = ['official', 'faq', 'hotel']
        results['title_correct_format'] = all(term in title.lower() for term in expected_terms)
        
        # Check H1 and H2
        h1_elements = page.locator('h1')
        results['has_h1'] = h1_elements.count() > 0
        
        h2_count = page.locator('h2').count()
        results['has_h2_questions'] = h2_count >= 3  # Assuming at least 3 questions
        
        # Re-check Quicktext script and watermark on FAQ page
        results['has_quicktext_script'] = results['has_quicktext_script'] or 'snippets.quicktext.im/static/faq-dom.min.js' in content
        results['has_watermark'] = results['has_watermark'] or 'dynamic faq for hotels powered by quicktext' in content
        
    except Exception as e:
        print(f"    Error analyzing FAQ page content: {str(e)}")

def analyze_all_qseo_hotels():
    """Main function to analyze all Q-SEO hotels from M25 sheet"""
    print("Fetching Q-SEO hotels from M25 sheet...")
    
    # Fetch data from MCP server
    sheet_data = fetch_m25_data()
    if not sheet_data:
        print("Failed to fetch data from MCP server")
        return
    
    # Extract Q-SEO hotels
    hotels = extract_qseo_hotels(sheet_data)
    if not hotels:
        print("No Q-SEO hotels found")
        return
    
    print(f"\nStarting analysis of {len(hotels)} Q-SEO hotels...\n")
    
    all_results = []
    output_file = f"qseo_analysis_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    try:
        for i, hotel in enumerate(hotels, 1):
            try:
                print(f"[{i}/{len(hotels)}] Analyzing: {hotel['hotel_name']}")
                result = analyze_hotel_website(
                    hotel['url'], 
                    hotel['hotel_name'], 
                    hotel.get('am_name', '')
                )
                result.update({
                    'row_number': hotel['row_number'],
                    'hotel_name': hotel['hotel_name'],
                    'url': hotel['url'],
                    'am_name': hotel.get('am_name', '')
                })
                all_results.append(result)
                
                # Print summary for each hotel
                print("  Results:")
                print(f"    - Quicktext Script: {'[YES]' if result['has_quicktext_script'] else '[NO]'}")
                print(f"    - Watermark Found: {'[YES]' if result['has_watermark'] else '[NO]'}")
                print(f"    - FAQ Location: {result['faq_location'] or 'Not found'}")
                print(f"    - Title Format: {'[YES]' if result['title_correct_format'] else '[NO]'}")
                print(f"    - H1 Present: {'[YES]' if result['has_h1'] else '[NO]'}")
                print(f"    - H2 Questions: {'[YES]' if result['has_h2_questions'] else '[NO]'}")
                print(f"    - FAQ in Footer: {'[YES]' if result['faq_in_footer'] else '[NO]'}")
                print(f"    - FAQ in URL: {'[YES]' if result['faq_url_contains_faq'] else '[NO]'}")
                if result.get('faq_page_url'):
                    print(f"    - FAQ Page: {result['faq_page_url']}")
                if result.get('error'):
                    print(f"    - Error: {result['error']}")
                print()
                
                # Save results after each hotel to prevent data loss
                if i % 5 == 0 or i == len(hotels):
                    df = pd.DataFrame(all_results)
                    df.to_excel(output_file, index=False)
                
                # Small delay between requests to be respectful
                time.sleep(2)
                
            except Exception as e:
                print(f"Error analyzing {hotel.get('hotel_name', 'Unknown')}: {str(e)}")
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
            print(f"Total Q-SEO hotels analyzed: {total_hotels}")
            print(f"Fully compliant hotels: {compliant_hotels}")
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
    analyze_all_qseo_hotels()
