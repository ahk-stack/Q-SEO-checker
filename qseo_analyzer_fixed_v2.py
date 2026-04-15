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

def validate_faq_url_exists(url, page):
    """Validate that a URL actually exists and is accessible"""
    try:
        response = page.request.get(url)
        return response.status == 200
    except:
        return False

def comprehensive_faq_search(page, base_url, max_depth=3):
    """Comprehensive FAQ search that explores navigation and tricky placements"""
    faq_links = []
    visited_urls = set()
    urls_to_visit = [base_url]
    
    for depth in range(max_depth):
        new_urls_to_visit = []
        
        for url in urls_to_visit:
            if url in visited_urls:
                continue
                
            visited_urls.add(url)
            
            try:
                # Navigate to the page
                page.goto(url, timeout=30000)
                time.sleep(2)
                
                # Get all links on current page
                all_links = page.locator('a').all()
                
                for link in all_links:
                    try:
                        href = link.get_attribute('href')
                        if not href:
                            continue
                            
                        # Convert relative URLs to absolute
                        if not href.startswith(('http://', 'https://')):
                            href = urljoin(base_url, href)
                        
                        # Skip external URLs and already visited
                        if not href.startswith(base_url) or href in visited_urls:
                            continue
                            
                        link_text = link.inner_text().lower() if link.inner_text() else ""
                        href_lower = href.lower()
                        
                        # Comprehensive FAQ patterns
                        faq_patterns = [
                            'faq', 'f.a.q', 'frequently asked', 'questions', 'help',
                            'preguntas frecuentes', 'questions fréquentes', 'domande frequenti',
                            'support', 'info', 'details', 'more info', 'learn more',
                            'guest services', 'concierge', 'information', 'assistance'
                        ]
                        
                        # Check for FAQ indicators
                        is_faq_link = any(pattern in link_text for pattern in faq_patterns) or \
                                     any(pattern in href_lower for pattern in faq_patterns)
                        
                        # Additional checks for tricky FAQ links
                        if not is_faq_link:
                            # Check for links that might lead to FAQ sections
                            parent_text = link.locator('..').inner_text().lower() if link.locator('..').count() > 0 else ""
                            if any(pattern in parent_text for pattern in faq_patterns):
                                is_faq_link = True
                        
                        if is_faq_link:
                            # Validate the URL exists
                            if validate_faq_url_exists(href, page):
                                faq_links.append(href)
                                print(f"    Found FAQ link: {href}")
                        elif depth < max_depth - 1:
                            # Add to next level of exploration for non-FAQ links
                            new_urls_to_visit.append(href)
                            
                    except Exception as e:
                        continue
                        
            except Exception as e:
                continue
        
        urls_to_visit = new_urls_to_visit[:10]  # Limit exploration to prevent infinite loops
    
    return list(set(faq_links))  # Remove duplicates

def find_hidden_faq_content(page):
    """Search for FAQ content that might be hidden or in dynamic elements"""
    try:
        # Wait for dynamic content to load
        page.wait_for_load_state('networkidle', timeout=10000)
        
        # Check for FAQ content in various locations
        faq_content_found = False
        
        # 1. Check for common FAQ selectors
        faq_selectors = [
            '.faq', '#faq', '[class*="faq"]', '[id*="faq"]',
            '.questions', '#questions', '[class*="question"]', '[id*="question"]',
            '.accordion', '.toggle', '.collapse', '[class*="accordion"]',
            '[data-toggle="collapse"]', '[data-bs-toggle="collapse"]',
            '.quicktext-faq', '[id*="quicktext"]'
        ]
        
        for selector in faq_selectors:
            try:
                elements = page.locator(selector)
                if elements.count() > 0:
                    # Try to click/toggle to reveal content
                    for i in range(min(elements.count(), 5)):
                        try:
                            element = elements.nth(i)
                            # Check if it's clickable/toggleable
                            if element.is_visible():
                                element.click()
                                time.sleep(1)
                        except:
                            continue
                    faq_content_found = True
                    break
            except:
                continue
        
        # 2. Check for FAQ content in script tags (dynamic content)
        page_html = page.content()
        if 'quicktext' in page_html.lower() or 'faq' in page_html.lower():
            # Look for FAQ content in JavaScript
            script_content = page.locator('script').all_inner_texts()
            for script in script_content:
                if any(term in script.lower() for term in ['faq', 'question', 'quicktext', 'frequently']):
                    faq_content_found = True
                    break
        
        # 3. Check for FAQ content after scrolling (lazy loaded content)
        page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        time.sleep(2)
        
        # 4. Check for FAQ content in modals or popups
        modal_selectors = ['.modal', '.popup', '.dialog', '[role="dialog"]']
        for selector in modal_selectors:
            try:
                modal = page.locator(selector).first
                if modal.count() > 0:
                    modal_text = modal.inner_text().lower()
                    if any(term in modal_text for term in ['faq', 'question', 'frequently']):
                        faq_content_found = True
                        break
            except:
                continue
        
        return faq_content_found
        
    except Exception as e:
        print(f"    Error searching for hidden FAQ content: {str(e)}")
        return False

def find_faq_links_improved(page, base_url):
    """Improved FAQ link detection with comprehensive search"""
    faq_links = []
    
    try:
        # First, do a comprehensive search across the site
        faq_links = comprehensive_faq_search(page, base_url)
        
        # If no FAQ links found, check for hidden FAQ content on current page
        if not faq_links:
            if find_hidden_faq_content(page):
                # FAQ content found on current page
                return [page.url]
        
        return faq_links
        
    except Exception as e:
        print(f"    Error in comprehensive FAQ search: {str(e)}")
        return faq_links

def check_footer_for_faq(page):
    """Improved footer FAQ detection"""
    try:
        # Check multiple footer selectors
        footer_selectors = ['footer', '.footer', '#footer', '[class*="footer"]', '[id*="footer"]']
        
        for selector in footer_selectors:
            try:
                footer_element = page.locator(selector).first
                if footer_element.count() > 0:
                    footer_content = footer_element.inner_text().lower()
                    footer_html = footer_element.inner_html().lower()
                    
                    # Check for FAQ links in footer
                    faq_in_footer = any(term in footer_content for term in [
                        'faq', 'f.a.q', 'frequently asked', 'questions', 'help'
                    ])
                    
                    if faq_in_footer:
                        return True
                        
            except:
                continue
                
        return False
        
    except:
        return False

def analyze_headings_improved(page):
    """Improved heading analysis that validates content"""
    try:
        # Check H1 elements
        h1_elements = page.locator('h1')
        h1_count = h1_elements.count()
        has_valid_h1 = False
        
        if h1_count > 0:
            for i in range(h1_count):
                h1_text = h1_elements.nth(i).inner_text().strip()
                if h1_text and len(h1_text) > 0:
                    has_valid_h1 = True
                    break
        
        # Check H2 elements for FAQ questions
        h2_elements = page.locator('h2')
        h2_count = h2_elements.count()
        faq_question_count = 0
        
        if h2_count > 0:
            for i in range(h2_count):
                h2_text = h2_elements.nth(i).inner_text().strip()
                # Check if H2 looks like a question (contains ? or starts with question words)
                if h2_text and (
                    '?' in h2_text or
                    h2_text.lower().startswith(('what', 'when', 'where', 'how', 'why', 'which', 'who', 'can', 'do', 'does', 'is', 'are'))
                ):
                    faq_question_count += 1
        
        return {
            'has_h1': has_valid_h1,
            'has_h2_questions': faq_question_count >= 3,
            'h1_count': h1_count,
            'h2_count': h2_count,
            'faq_question_count': faq_question_count
        }
        
    except Exception as e:
        print(f"    Error analyzing headings: {str(e)}")
        return {
            'has_h1': False,
            'has_h2_questions': False,
            'h1_count': 0,
            'h2_count': 0,
            'faq_question_count': 0
        }

def validate_title_format_improved(page):
    """Improved title format validation"""
    try:
        title = page.title().lower().strip()
        
        # More flexible title validation
        required_terms = ['faq']
        preferred_terms = ['official', 'hotel', 'questions']
        
        # Must contain 'faq'
        has_required = all(term in title for term in required_terms)
        
        # Should contain at least one preferred term
        has_preferred = any(term in title for term in preferred_terms)
        
        return has_required and has_preferred
        
    except:
        return False

def analyze_hotel_website(url, hotel_name='', am_name=''):
    """Analyze a single hotel website for Q-SEO compliance"""
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True)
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
                    # FAQ is on the current page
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

def check_has_faq_content_on_page(page):
    """Check if the current page already contains FAQ content"""
    try:
        content = page.content().lower()
        
        # Look for FAQ indicators
        faq_indicators = [
            'frequently asked questions',
            'faq',
            'dynamic faq for hotels',
            'quicktext',
            'snippets.quicktext.im'
        ]
        
        # Check for FAQ structure
        has_faq_structure = False
        h2_elements = page.locator('h2')
        if h2_elements.count() > 0:
            question_count = 0
            for i in range(min(h2_elements.count(), 10)):  # Check first 10 H2s
                h2_text = h2_elements.nth(i).inner_text().lower()
                if '?' in h2_text or any(word in h2_text for word in ['what', 'when', 'where', 'how', 'why']):
                    question_count += 1
            has_faq_structure = question_count >= 3
        
        return any(indicator in content for indicator in faq_indicators) or has_faq_structure
        
    except:
        return False

def analyze_faq_page_improved(page, results):
    """Improved FAQ page analysis"""
    try:
        # Improved title validation
        results['title_correct_format'] = validate_title_format_improved(page)
        
        # Improved heading analysis
        heading_analysis = analyze_headings_improved(page)
        results.update(heading_analysis)
        
        # Re-check Quicktext script and watermark on FAQ page
        content = page.content().lower()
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
    output_file = f"qseo_analysis_results_fixed_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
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
