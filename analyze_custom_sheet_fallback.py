from playwright.sync_api import sync_playwright
import pandas as pd
from urllib.parse import urlparse, urljoin
import time
import requests
import json
from datetime import datetime
import re

# Import the enhanced analysis functions
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def validate_faq_url_exists(url, page):
    """Validate that a URL actually exists and is accessible"""
    try:
        response = page.request.get(url)
        return response.status == 200
    except:
        return False

def find_faq_links_improved(page, base_url):
    """Improved FAQ link detection with comprehensive search"""
    faq_links = []
    
    try:
        # Get all links on the page
        all_links = page.locator('a').all()
        
        for link in all_links:
            try:
                href = link.get_attribute('href')
                if not href:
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
                
                # Check if link text or URL contains FAQ patterns
                is_faq_link = any(pattern in link_text for pattern in faq_patterns) or \
                             any(pattern in href_lower for pattern in faq_patterns)
                
                if is_faq_link:
                    # Convert relative URLs to absolute
                    if not href.startswith(('http://', 'https://')):
                        href = urljoin(base_url, href)
                    
                    # Validate the URL exists
                    if validate_faq_url_exists(href, page):
                        faq_links.append(href)
                        
            except Exception as e:
                continue
                
    except Exception as e:
        print(f"    Error finding FAQ links: {str(e)}")
    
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
            # Navigate to main page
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
            
            # Enhanced FAQ detection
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
                                if check_has_faq_content_on_page(page):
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

def analyze_urls_from_list(urls):
    """Analyze a list of URLs"""
    print(f"Starting enhanced Q-SEO analysis of {len(urls)} websites...\n")
    
    all_results = []
    output_file = f"qseo_custom_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    try:
        for i, url_data in enumerate(urls, 1):
            try:
                print(f"[{i}/{len(urls)}] Analyzing: {url_data['hotel_name']}")
                result = analyze_hotel_website_enhanced(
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

# Sample URLs for testing - replace with actual URLs from your Google Sheet
sample_urls = [
    {'hotel_name': 'Sample Hotel 1', 'url': 'https://example-hotel1.com', 'row_number': 1},
    {'hotel_name': 'Sample Hotel 2', 'url': 'https://example-hotel2.com', 'row_number': 2},
    # Add more URLs here...
]

if __name__ == "__main__":
    print("=== Q-SEO Custom Analysis (Fallback Mode) ===")
    print("MCP server not available. Using fallback mode.")
    print("Please update the 'sample_urls' list with your actual URLs from Google Sheet column C.")
    print()
    
    # For now, use sample data - replace with actual URLs
    if len(sample_urls) == 2:  # Only sample data present
        print("Please update the sample_urls list in the script with your actual URLs.")
        print("Example format:")
        print("sample_urls = [")
        print("    {'hotel_name': 'Hotel Name', 'url': 'https://hotel-website.com', 'row_number': 1},")
        print("    {'hotel_name': 'Another Hotel', 'url': 'https://another-hotel.com', 'row_number': 2},")
        print("]")
    else:
        analyze_urls_from_list(sample_urls)
