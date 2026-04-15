from playwright.sync_api import sync_playwright
import pandas as pd
from urllib.parse import urlparse, urljoin
import time
import requests
import json
from datetime import datetime
import re
import sys
import os

def validate_faq_url_exists_robust(url, page):
    """Robust URL validation with multiple checks"""
    try:
        # First try a HEAD request (lighter)
        response = page.request.get(url, timeout=10000)
        
        # Check if response is successful
        if response.status == 200:
            # Additional check: verify page actually loads
            try:
                page.goto(url, timeout=15000)
                time.sleep(1)
                
                # Check if page has content and not an error page
                page_content = page.content().lower()
                
                # Common error page indicators
                error_indicators = [
                    '404 not found', 'page not found', 'error 404',
                    'file not found', 'not found', 'error occurred',
                    'access denied', 'forbidden', 'unauthorized'
                ]
                
                if not any(indicator in page_content for indicator in error_indicators):
                    return True
                else:
                    print(f"    URL {url} leads to error page")
                    return False
                    
            except Exception as e:
                print(f"    Failed to load {url}: {str(e)}")
                return False
        else:
            print(f"    URL {url} returned status {response.status}")
            return False
            
    except Exception as e:
        print(f"    Error validating {url}: {str(e)}")
        return False

def detect_faq_script_robust(page):
    """Enhanced FAQ script detection"""
    try:
        content = page.content()
        
        # Multiple Quicktext script patterns
        script_patterns = [
            'snippets.quicktext.im/static/faq-dom.min.js',
            'quicktext.im/static/faq-dom',
            'faq-dom.min.js',
            'quicktext faq script',
            'dynamic faq for hotels'
        ]
        
        script_found = False
        
        # Check in page content
        for pattern in script_patterns:
            if pattern in content.lower():
                script_found = True
                print(f"    Found FAQ script pattern: {pattern}")
                break
        
        # Also check in script tags specifically
        if not script_found:
            try:
                script_elements = page.locator('script').all()
                for script in script_elements[:20]:  # Check first 20 scripts
                    script_content = script.get_attribute('src') or ''
                    if any(pattern in script_content.lower() for pattern in script_patterns):
                        script_found = True
                        print(f"    Found FAQ script in src: {script_content[:100]}...")
                        break
            except:
                pass
        
        return script_found
        
    except Exception as e:
        print(f"    Error detecting FAQ script: {str(e)}")
        return False

def detect_faq_watermark_robust(page):
    """Enhanced watermark detection"""
    try:
        content = page.content().lower()
        
        # Multiple watermark patterns
        watermark_patterns = [
            'dynamic faq for hotels powered by quicktext',
            'powered by quicktext',
            'quicktext faq',
            'faq powered by quicktext'
        ]
        
        for pattern in watermark_patterns:
            if pattern in content:
                print(f"    Found watermark pattern: {pattern}")
                return True
        
        return False
        
    except Exception as e:
        print(f"    Error detecting watermark: {str(e)}")
        return False

def find_faq_links_multilingual(page, base_url):
    """Multilingual FAQ link detection with comprehensive browsing"""
    faq_links = []
    
    try:
        # Get all links on page
        all_links = page.locator('a').all()
        
        # Multilingual FAQ patterns
        faq_patterns = {
            'en': ['faq', 'f.a.q', 'frequently asked questions', 'questions', 'help', 'support'],
            'es': ['preguntas frecuentes', 'preguntas', 'faq', 'ayuda', 'soporte'],
            'fr': ['questions fréquentes', 'faq', 'aide', 'support', 'questions'],
            'it': ['domande frequenti', 'faq', 'aiuto', 'supporto', 'domande'],
            'de': ['häufig gestellte fragen', 'faq', 'hilfe', 'unterstützung'],
            'pt': ['perguntas frequentes', 'faq', 'ajuda', 'suporte', 'perguntas']
        }
        
        # Combine all patterns for detection
        all_patterns = []
        for lang_patterns in faq_patterns.values():
            all_patterns.extend(lang_patterns)
        
        for link in all_links:
            try:
                href = link.get_attribute('href')
                if not href:
                    continue
                    
                link_text = link.inner_text().lower().strip() if link.inner_text() else ""
                href_lower = href.lower()
                
                # Check if link text or URL contains any FAQ pattern
                is_faq_link = any(pattern in link_text for pattern in all_patterns) or \
                             any(pattern in href_lower for pattern in all_patterns)
                
                if is_faq_link:
                    # Convert relative URLs to absolute
                    if not href.startswith(('http://', 'https://')):
                        href = urljoin(base_url, href)
                    
                    # Strict validation - only add if URL actually exists
                    if validate_faq_url_exists_robust(href, page):
                        faq_links.append(href)
                        print(f"    Validated FAQ link: {href}")
                    else:
                        print(f"    Discarded invalid FAQ link: {href}")
                        
            except Exception as e:
                continue
                
    except Exception as e:
        print(f"    Error finding FAQ links: {str(e)}")
    
    return faq_links

def browse_for_faq_page(page, base_url):
    """Browse website to find FAQ page by exploring navigation"""
    potential_faq_urls = []
    
    try:
        # Common FAQ URL patterns to try
        common_patterns = [
            '/faq', '/faqs', '/questions', '/help', '/support',
            '/info', '/information', '/guest-services', '/concierge',
            '/preguntas-frecuentes', '/preguntas', '/ayuda',
            '/questions-frequentes', '/aide', '/domande-frequenti'
        ]
        
        for pattern in common_patterns:
            test_url = urljoin(base_url, pattern)
            if validate_faq_url_exists_robust(test_url, page):
                potential_faq_urls.append(test_url)
                print(f"    Found FAQ page at common pattern: {test_url}")
        
        # Try clicking on navigation links that might lead to FAQ
        nav_selectors = [
            'nav a', '.nav a', '.navigation a', '.menu a',
            '[role="navigation"] a', '.main-menu a'
        ]
        
        for selector in nav_selectors:
            try:
                nav_links = page.locator(selector).all()
                for link in nav_links[:10]:  # Check first 10 nav links
                    try:
                        href = link.get_attribute('href')
                        if not href:
                            continue
                        
                        link_text = link.inner_text().lower().strip() if link.inner_text() else ""
                        
                        # Check if nav link might lead to FAQ
                        faq_indicators = ['faq', 'questions', 'help', 'support', 'info', 'preguntas', 'ayuda']
                        if any(indicator in link_text for indicator in faq_indicators):
                            if not href.startswith(('http://', 'https://')):
                                href = urljoin(base_url, href)
                            
                            if validate_faq_url_exists_robust(href, page):
                                potential_faq_urls.append(href)
                                print(f"    Found FAQ via navigation: {href}")
                                break
                    except:
                        continue
            except:
                continue
        
        return potential_faq_urls
        
    except Exception as e:
        print(f"    Error browsing for FAQ page: {str(e)}")
        return []

def analyze_headings_robust(page):
    """Robust heading analysis with proper tag detection"""
    try:
        # Check H1 elements
        h1_elements = page.locator('h1')
        h1_count = h1_elements.count()
        has_valid_h1 = False
        
        if h1_count > 0:
            for i in range(h1_count):
                try:
                    h1_text = h1_elements.nth(i).inner_text().strip()
                    if h1_text and len(h1_text) > 0 and not h1_text.isspace():
                        has_valid_h1 = True
                        print(f"    Found valid H1: {h1_text[:50]}...")
                        break
                except:
                    continue
        
        # Check H2 elements for FAQ questions
        h2_elements = page.locator('h2')
        h2_count = h2_elements.count()
        faq_question_count = 0
        
        if h2_count > 0:
            for i in range(h2_count):
                try:
                    h2_text = h2_elements.nth(i).inner_text().strip()
                    if h2_text and len(h2_text) > 0 and not h2_text.isspace():
                        # Check if H2 looks like a question
                        is_question = (
                            '?' in h2_text or
                            h2_text.lower().startswith(('what', 'when', 'where', 'how', 'why', 'which', 'who', 'can', 'do', 'does', 'is', 'are')) or
                            any(word in h2_text.lower() for word in ['question', 'answer', 'faq'])
                        )
                        if is_question:
                            faq_question_count += 1
                            print(f"    Found FAQ question H2: {h2_text[:50]}...")
                except:
                    continue
        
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

def validate_title_format_robust(page):
    """Robust title format validation"""
    try:
        title = page.title().strip()
        title_lower = title.lower()
        
        print(f"    Page title: {title}")
        
        # More flexible but accurate title validation
        # Must contain FAQ-related terms (multilingual)
        faq_terms = [
            'faq', 'f.a.q', 'frequently asked', 'questions',
            'preguntas frecuentes', 'preguntas', 'questions fréquentes',
            'domande frequenti', 'häufig gestellte fragen'
        ]
        has_faq_term = any(term in title_lower for term in faq_terms)
        
        # Should contain hotel-related terms (preferred, not strictly required)
        hotel_terms = ['hotel', 'official', 'accommodation', 'resort', 'inn', 'lodge']
        has_hotel_term = any(term in title_lower for term in hotel_terms)
        
        # Title must be meaningful (not just "FAQ" or "Questions")
        is_meaningful = len(title) > 10 and not title_lower in ['faq', 'questions', 'frequently asked questions']
        
        return has_faq_term and (has_hotel_term or is_meaningful)
        
    except Exception as e:
        print(f"    Error validating title: {str(e)}")
        return False

def check_footer_faq_robust(page):
    """Robust footer FAQ detection"""
    try:
        # Multiple footer selectors
        footer_selectors = [
            'footer', '.footer', '#footer', '[class*="footer"]', '[id*="footer"]',
            '.site-footer', '[class*="site-footer"]', '[role="contentinfo"]'
        ]
        
        for selector in footer_selectors:
            try:
                footer_element = page.locator(selector).first
                if footer_element.count() > 0:
                    footer_text = footer_element.inner_text().lower()
                    footer_html = footer_element.inner_html().lower()
                    
                    # Multilingual FAQ terms for footer
                    faq_terms = [
                        'faq', 'f.a.q', 'frequently asked', 'questions', 'help',
                        'preguntas frecuentes', 'preguntas', 'ayuda'
                    ]
                    has_faq_in_footer = any(term in footer_text for term in faq_terms)
                    
                    if has_faq_in_footer:
                        print(f"    Found FAQ in footer using selector: {selector}")
                        return True
                        
            except:
                continue
                
        return False
        
    except Exception as e:
        print(f"    Error checking footer: {str(e)}")
        return False

def analyze_hotel_website_comprehensive(url, hotel_name=''):
    """Comprehensive Q-SEO analysis with multilingual and browsing capabilities"""
    with sync_playwright() as p:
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
            print(f"  Analyzing {url}...")
            page.goto(url, timeout=60000)
            time.sleep(3)
            
            base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            
            # Enhanced script detection
            results['has_quicktext_script'] = detect_faq_script_robust(page)
            
            # Enhanced watermark detection  
            results['has_watermark'] = detect_faq_watermark_robust(page)
            
            # Enhanced footer detection
            results['faq_in_footer'] = check_footer_faq_robust(page)
            
            # Multilingual FAQ link detection
            faq_links = find_faq_links_multilingual(page, base_url)
            
            if faq_links:
                faq_href = faq_links[0]
                results['faq_page_url'] = faq_href
                results['faq_url_contains_faq'] = 'faq' in faq_href.lower()
                
                current_url = page.url
                if current_url.rstrip('/') == faq_href.rstrip('/'):
                    results['faq_location'] = 'homepage'
                    # Analyze current page
                    results['title_correct_format'] = validate_title_format_robust(page)
                    heading_analysis = analyze_headings_robust(page)
                    results.update(heading_analysis)
                else:
                    results['faq_location'] = 'dedicated_page'
                    try:
                        page.goto(faq_href, timeout=30000)
                        time.sleep(2)
                        results['faq_page_accessible'] = True
                        
                        # Analyze FAQ page
                        results['title_correct_format'] = validate_title_format_robust(page)
                        heading_analysis = analyze_headings_robust(page)
                        results.update(heading_analysis)
                        
                    except Exception as e:
                        print(f"    Error accessing FAQ page: {str(e)}")
                        results['faq_page_accessible'] = False
                        results['error'] = f"FAQ page not accessible: {str(e)}"
            else:
                # Browse website to find FAQ page
                potential_faq_urls = browse_for_faq_page(page, base_url)
                
                if potential_faq_urls:
                    faq_href = potential_faq_urls[0]
                    results['faq_page_url'] = faq_href
                    results['faq_url_contains_faq'] = 'faq' in faq_href.lower()
                    results['faq_location'] = 'dedicated_page'
                    
                    try:
                        page.goto(faq_href, timeout=30000)
                        time.sleep(2)
                        results['faq_page_accessible'] = True
                        
                        # Analyze FAQ page
                        results['title_correct_format'] = validate_title_format_robust(page)
                        heading_analysis = analyze_headings_robust(page)
                        results.update(heading_analysis)
                        
                    except Exception as e:
                        print(f"    Error accessing found FAQ page: {str(e)}")
                        results['faq_page_accessible'] = False
                        results['error'] = f"FAQ page not accessible: {str(e)}"
                else:
                    # Check if FAQ content is on current page
                    page_content = page.content().lower()
                    faq_indicators = [
                        'frequently asked questions', 'faq', 'dynamic faq for hotels',
                        'quicktext', 'snippets.quicktext.im',
                        'preguntas frecuentes', 'questions fréquentes'
                    ]
                    
                    if any(indicator in page_content for indicator in faq_indicators):
                        results['faq_location'] = 'homepage'
                        results['title_correct_format'] = validate_title_format_robust(page)
                        heading_analysis = analyze_headings_robust(page)
                        results.update(heading_analysis)
                    else:
                        results['faq_location'] = 'not_found'
            
            return results
            
        except Exception as e:
            print(f"    Error analyzing {url}: {str(e)}")
            results['error'] = str(e)
            return results
        finally:
            browser.close()

def get_sheet_data_column_b():
    """Get data from Google Sheet column B (URL)"""
    sheet_id = "1pRWnDxdNZ0mMYfHwICU6DwnEk5ymykY8qVgvgamp65o"
    gid = "1103093326"
    
    # Google Sheets CSV export URL
    csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    
    try:
        print(f"Fetching data from Google Sheet (Column B - URLs)...")
        response = requests.get(csv_url, timeout=30)
        response.raise_for_status()
        
        # Parse CSV data
        from io import StringIO
        csv_data = StringIO(response.text)
        df = pd.read_csv(csv_data)
        
        print(f"Successfully fetched {len(df)} rows from Google Sheet")
        return df
        
    except Exception as e:
        print(f"Error fetching Google Sheet: {str(e)}")
        return None

def extract_urls_column_b(df):
    """Extract URLs from column B (index 1) of dataframe"""
    urls_to_analyze = []
    
    if df is None or len(df) == 0:
        print("No data found in sheet")
        return []
    
    print(f"Processing {len(df)} rows from Google Sheet (Column B)...")
    
    for i, row in df.iterrows():
        try:
            # Get URL from column B (index 1)
            url = None
            if len(row) > 1:  # Check if column B exists
                url_cell = row.iloc[1]  # Second column
                if pd.notna(url_cell):
                    url = str(url_cell).strip()
            
            # Also try to find by column names
            if not url or not url.startswith('http'):
                for col_name, value in row.items():
                    if 'url' in str(col_name).lower() or 'website' in str(col_name).lower():
                        if pd.notna(value) and str(value).strip():
                            url = str(value).strip()
                            break
            
            # Clean and validate URL
            if url and url.lower().startswith('http'):
                # Extract hotel name from other columns for better reporting
                hotel_name = f"Hotel {i+1}"  # Default
                for col_name, value in row.items():
                    if any(term in str(col_name).lower() for term in ['hotel', 'name', 'property']):
                        if pd.notna(value) and str(value).strip():
                            hotel_name = str(value).strip()
                            break
                
                urls_to_analyze.append({
                    'hotel_name': hotel_name,
                    'url': url,
                    'row_number': i + 1
                })
                print(f"Found URL: {hotel_name} - {url}")
            elif url:
                print(f"Skipping invalid URL in row {i+1}: {url}")
                
        except Exception as e:
            print(f"Error processing row {i+1}: {str(e)}")
            continue
    
    print(f"\nFound {len(urls_to_analyze)} valid URLs to analyze")
    return urls_to_analyze

def analyze_all_urls_comprehensive():
    """Main function to analyze all URLs with comprehensive detection"""
    print("=== Comprehensive Q-SEO Analysis ===")
    print("Enhanced features:")
    print("- URL extraction from Column B")
    print("- Multilingual FAQ detection") 
    print("- Website browsing for FAQ pages")
    print("- Robust validation")
    print()
    
    # Get sheet data
    df = get_sheet_data_column_b()
    if df is None:
        print("Failed to fetch Google Sheet data.")
        return
    
    # Extract URLs from column B
    urls = extract_urls_column_b(df)
    if not urls:
        print("No valid URLs found in column B")
        return
    
    print(f"\nStarting comprehensive analysis of {len(urls)} websites...\n")
    
    all_results = []
    output_file = f"qseo_comprehensive_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    try:
        for i, url_data in enumerate(urls, 1):
            try:
                print(f"[{i}/{len(urls)}] Analyzing: {url_data['hotel_name']}")
                result = analyze_hotel_website_comprehensive(
                    url_data['url'], 
                    url_data['hotel_name']
                )
                result.update({
                    'row_number': url_data.get('row_number', i),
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
                
                # Save results frequently
                if i % 5 == 0 or i == len(urls):
                    df = pd.DataFrame(all_results)
                    df.to_excel(output_file, index=False)
                
                time.sleep(2)
                
            except Exception as e:
                print(f"Error analyzing {url_data.get('hotel_name', 'Unknown')}: {str(e)}")
                continue
        
        # Final save
        df = pd.DataFrame(all_results)
        df.to_excel(output_file, index=False)
        print(f"\nComprehensive analysis complete. Results saved to {output_file}")
        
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
        print("\nAnalysis interrupted. Saving current results...")
        if all_results:
            df = pd.DataFrame(all_results)
            df.to_excel(output_file, index=False)
            print(f"Partial results saved to {output_file}")
        return all_results

if __name__ == "__main__":
    analyze_all_urls_comprehensive()
