import pandas as pd
import os
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin

def analyze_website_improved(url, hotel_name=''):
    """Improved analysis with better FAQ detection."""
    result = {
        'Website URL': url,
        'Hotel Name': hotel_name,
        'FAQ Page URL': '',
        'FAQ Location': 'not_found',
        'Watermark Status': 'No',
        'FAQ in Footer': 'No',
        'FAQ Title H1 Tag': 'Not Found',
        'FAQ Questions H2 Tag': 'Not Found',
        'FAQ Title Text': 'No title found',
        'URL Contains FAQ': 'No',
        'Title Format Correct': 'No',
        'Notes': ''
    }
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            print(f"  Loading: {url}")
            page.goto(url, timeout=30000)
            time.sleep(3)
            
            # Get page title
            title = page.title()
            print(f"  Page title: {title}")
            
            # Get page content
            page_text = page.text_content('body').lower()
            
            # FAQ indicators in multiple languages
            faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse']
            
            # STEP 1: Check for FAQ content on main page
            main_page_has_faq = any(indicator in page_text for indicator in faq_indicators)
            
            # Look for actual questions (headings with ?)
            question_headings = page.evaluate("""() => {
                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .filter(el => el.textContent.includes('?'));
                return questions.map(q => ({
                    text: q.textContent.trim(),
                    tagName: q.tagName.toUpperCase()
                }));
            }""")
            
            # Look for FAQ headings on main page
            faq_headings_main = page.evaluate("""() => {
                const headings = [];
                for (let level = 1; level <= 6; level++) {
                    const elements = Array.from(document.querySelectorAll(`h${level}`));
                    elements.forEach(el => {
                        const text = el.textContent.trim().toLowerCase();
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse'];
                        if (faqIndicators.some(indicator => text.includes(indicator))) {
                            headings.push({
                                level: level,
                                text: el.textContent.trim(),
                                tagName: el.tagName.toUpperCase()
                            });
                        }
                    });
                }
                return headings;
            }""")
            
            print(f"  Main page has FAQ indicators: {main_page_has_faq}")
            print(f"  Questions found on main page: {len(question_headings)}")
            print(f"  FAQ headings on main page: {len(faq_headings_main)}")
            
            # If FAQ found on main page, that's our primary finding
            if main_page_has_faq and (question_headings or faq_headings_main):
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = 'FAQ content found on main page'
                
                if faq_headings_main:
                    result['FAQ Title H1 Tag'] = faq_headings_main[0]['tagName']
                    result['FAQ Title Text'] = faq_headings_main[0]['text']
                
                if question_headings:
                    result['FAQ Questions H2 Tag'] = question_headings[0]['tagName']
                
                print(f"  *** CONFIRMED: FAQ on main page ***")
                
            else:
                # STEP 2: Look for dedicated FAQ pages via links
                print(f"  --- Looking for dedicated FAQ pages ---")
                
                # Get all links on page
                links = page.evaluate("""() => {
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim().toLowerCase(),
                        selector: link.getAttribute('class') || ''
                    }));
                }""")
                
                print(f"  Total links found: {len(links)}")
                
                # Find potential FAQ links
                potential_faq_links = []
                for link in links:
                    text = link['text']
                    href = link['href']
                    
                    if any(indicator in text for indicator in faq_indicators):
                        potential_faq_links.append(link)
                        print(f"  Potential FAQ link: '{text}' -> {href}")
                
                # Test each potential FAQ link
                verified_faq_page = None
                for link in potential_faq_links:
                    href = link['href']
                    text = link['text']
                    
                    try:
                        print(f"    Testing: {href}")
                        response = page.request.get(href, timeout=8000)
                        if response.status == 200:
                            print(f"      Accessible (status {response.status})")
                            
                            # Navigate to check content
                            current_url = page.url
                            page.goto(href, timeout=12000)
                            time.sleep(2)
                            
                            # Check if this is actually a FAQ page
                            faq_page_text = page.text_content('body').lower()
                            page_has_faq_content = any(indicator in faq_page_text for indicator in faq_indicators)
                            
                            # Look for questions on this page
                            page_questions = page.evaluate("""() => {
                                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => el.textContent.includes('?'));
                                return questions.length;
                            }""")
                            
                            print(f"      Page has FAQ content: {page_has_faq_content}")
                            print(f"      Questions on page: {page_questions}")
                            
                            if page_has_faq_content or page_questions > 0:
                                # This is a real FAQ page
                                verified_faq_page = href
                                result['FAQ Page URL'] = href
                                result['FAQ Location'] = 'dedicated_page'
                                result['URL Contains FAQ'] = 'Yes'
                                result['Notes'] = f'Dedicated FAQ page verified: {text}'
                                
                                print(f"      *** CONFIRMED: Real FAQ page found! ***")
                                
                                # Analyze headings on FAQ page
                                faq_headings_dedicated = page.evaluate("""() => {
                                    const headings = [];
                                    for (let level = 1; level <= 6; level++) {
                                        const elements = Array.from(document.querySelectorAll(`h${level}`));
                                        elements.forEach(el => {
                                            const text = el.textContent.trim().toLowerCase();
                                            const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse'];
                                            if (faqIndicators.some(indicator => text.includes(indicator))) {
                                                headings.push({
                                                    level: level,
                                                    text: el.textContent.trim(),
                                                    tagName: el.tagName.toUpperCase()
                                                });
                                            }
                                        });
                                    }
                                    return headings;
                                }""")
                                
                                if faq_headings_dedicated:
                                    result['FAQ Title H1 Tag'] = faq_headings_dedicated[0]['tagName']
                                    result['FAQ Title Text'] = faq_headings_dedicated[0]['text']
                                    print(f"      FAQ Title: {faq_headings_dedicated[0]['text']}")
                                
                                if page_questions > 0:
                                    page_question_tags = page.evaluate("""() => {
                                        const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                            .filter(el => el.textContent.includes('?'));
                                        return questions.map(q => q.tagName.toUpperCase());
                                    }""")
                                    if page_question_tags:
                                        result['FAQ Questions H2 Tag'] = page_question_tags[0]
                                
                                page.goto(current_url)  # Go back
                                break
                            else:
                                print(f"      Not a FAQ page, going back...")
                                page.goto(current_url)
                        else:
                            print(f"      Not accessible (status {response.status})")
                    except Exception as e:
                        print(f"      Error checking link: {str(e)}")
                        continue
                
                if not verified_faq_page:
                    print(f"    No verified FAQ page found")
                    result['Notes'] = 'No FAQ content found on main page or dedicated pages'
            
            # STEP 3: Check footer for FAQ links
            print(f"  --- Checking footer ---")
            footer_selectors = ['footer', '.footer', '#footer']
            for selector in footer_selectors:
                try:
                    footer = page.locator(selector).first
                    if footer.count() > 0:
                        footer_text = footer.text_content().lower()
                        if any(indicator in footer_text for indicator in faq_indicators):
                            result['FAQ in Footer'] = 'Yes'
                            print(f"  FAQ found in footer: {selector}")
                            break
                except:
                    continue
            
            # STEP 4: Check for watermark
            print(f"  --- Checking for watermark ---")
            watermark_texts = [
                "Dynamic FAQ for hotels powered by Quicktext",
                "FAQ dynamique pour hôtels générée par Quicktext",
                "Preguntas frecuentes dinámicas para hoteles desarrolladas por Quicktext",
                "FAQ dinamico per hotel generato da Quicktext",
                "Dynamische FAQ für Hotels powered by Quicktext",
                "FAQ dinâmica para hotéis desenvolvida por Quicktext"
            ]
            
            for watermark in watermark_texts:
                if watermark.lower() in page_text:
                    result['Watermark Status'] = 'Yes'
                    print(f"  Watermark detected: {watermark}")
                    break
            
            # STEP 5: Check title format compliance
            print(f"  --- Checking title format ---")
            title_lower = title.lower()
            title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
            title_has_official = any(indicator in title_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
            
            # Check hotel name in title
            hotel_name_words = hotel_name.lower().split()
            title_has_hotel = any(word in title_lower for word in hotel_name_words if len(word) > 2)
            
            print(f"  Title has FAQ: {title_has_faq}")
            print(f"  Title has official: {title_has_official}")
            print(f"  Title has hotel name: {title_has_hotel}")
            
            if title_has_faq and title_has_official and title_has_hotel:
                result['Title Format Correct'] = 'Yes'
                print(f"  *** Title is COMPLIANT ***")
            
            # Special case: Check FAQ heading for compliance
            if result['FAQ Title Text'] and result['FAQ Title Text'] != 'No title found':
                title_text_lower = result['FAQ Title Text'].lower()
                faq_heading_has_faq = any(indicator in title_text_lower for indicator in faq_indicators)
                faq_heading_has_official = any(indicator in title_text_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                faq_heading_has_hotel = any(word in title_text_lower for word in hotel_name_words if len(word) > 2)
                
                if faq_heading_has_faq and faq_heading_has_official and faq_heading_has_hotel:
                    result['Title Format Correct'] = 'Yes'
                    result['Notes'] += ' - FAQ heading is compliant'
                    print(f"  *** FAQ heading is COMPLIANT ***")
            
            browser.close()
            
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
    
    return result

def analyze_corporate_websites(url, hotel_name=''):
    """Special handling for corporate websites with subdomains."""
    result = analyze_website_improved(url, hotel_name)
    
    # For corporate sites, try to find hotel-specific subdomains
    try:
        parsed_url = urlparse(url)
        base_domain = parsed_url.netloc
        
        # Common hotel subdomain patterns
        hotel_subdomains = []
        hotel_name_parts = hotel_name.lower().split()
        
        for part in hotel_name_parts:
            if len(part) > 3:
                # Try different patterns
                patterns = [
                    f"{part}.{base_domain}",
                    f"{part.replace(' ', '')}.{base_domain}",
                    f"{part.replace(' ', '-')}.{base_domain}",
                    f"www.{part}.{base_domain}"
                ]
                hotel_subdomains.extend(patterns)
        
        print(f"  Checking subdomains for {hotel_name}: {hotel_subdomains[:3]}...")
        
        # Test each potential subdomain
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            for subdomain_url in hotel_subdomains:
                try:
                    full_url = f"https://{subdomain_url}" if not subdomain_url.startswith('http') else subdomain_url
                    print(f"    Testing: {full_url}")
                    
                    page.goto(full_url, timeout=10000)
                    time.sleep(2)
                    
                    # Quick check for FAQ content
                    page_text = page.text_content('body').lower()
                    faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']
                    
                    if any(indicator in page_text for indicator in faq_indicators):
                        print(f"      *** FOUND FAQ in subdomain! ***")
                        
                        # Update result if we found FAQ in subdomain
                        if result['FAQ Location'] == 'not_found':
                            result['FAQ Page URL'] = full_url
                            result['FAQ Location'] = 'dedicated_page'
                            result['URL Contains FAQ'] = 'Yes'
                            result['Notes'] = f'FAQ found in hotel subdomain: {subdomain_url}'
                            
                            # Get FAQ title
                            headings = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas'];
                                const headings = [];
                                for (let level = 1; level <= 6; level++) {
                                    const elements = Array.from(document.querySelectorAll(`h${level}`));
                                    elements.forEach(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        if (faqIndicators.some(indicator => text.includes(indicator))) {
                                            headings.push({
                                                level: level,
                                                text: el.textContent.trim(),
                                                tagName: el.tagName.toUpperCase()
                                            });
                                        }
                                    });
                                }
                                return headings;
                            }""")
                            
                            if headings:
                                result['FAQ Title H1 Tag'] = headings[0]['tagName']
                                result['FAQ Title Text'] = headings[0]['text']
                        
                        break
                        
                except Exception as e:
                    print(f"      Error testing {full_url}: {str(e)}")
                    continue
            
            browser.close()
            
    except Exception as e:
        print(f"  Error in corporate analysis: {str(e)}")
    
    return result

def run_improved_analysis(input_file, max_urls=405):
    """Run improved Q-SEO analysis."""
    print(f"Running IMPROVED Q-SEO Analysis on {max_urls} Websites")
    print(f"Reading URLs from: {input_file}")
    print("=" * 80)
    
    try:
        df = pd.read_excel(input_file)
        
        url_column = next((col for col in df.columns if col.lower() == 'website url'), None)
        if url_column is None:
            raise ValueError("No column named 'Website URL' found in the Excel file.")
        
        name_column = next((col for col in df.columns if 'name' in col.lower() and col.lower() != 'url'), None)
        
        results = []
        
        for idx, row in df.head(max_urls).iterrows():
            url = row[url_column]
            
            if not isinstance(url, str) or not url.startswith(('http://', 'https://')):
                print(f"\nSkipping invalid URL at row {idx + 2}: {url}")
                continue
            
            hotel_name = row[name_column] if name_column and name_column in row and pd.notna(row[name_column]) else ''
            
            print(f"\n{idx + 1}/{min(len(df), max_urls)}: {hotel_name or 'Unnamed Hotel'}")
            print("-" * 50)
            
            # Special handling for corporate websites
            if any(corporate in url.lower() for corporate in ['369degres.com', 'krystal.com']):
                result = analyze_corporate_websites(url, str(hotel_name) if pd.notna(hotel_name) else '')
            else:
                result = analyze_website_improved(url, str(hotel_name) if pd.notna(hotel_name) else '')
            
            results.append(result)
            
            # Print summary
            print(f"\n  Summary:")
            print(f"  - FAQ Page URL: {result['FAQ Page URL'] or 'Not found'}")
            print(f"  - FAQ Location: {result['FAQ Location']}")
            print(f"  - FAQ Title: {result['FAQ Title Text']}")
            print(f"  - Watermark: {result['Watermark Status']}")
            print(f"  - Title Format Correct: {result['Title Format Correct']}")
            print(f"  - Notes: {result['Notes']}")
        
        # Create DataFrame and save
        if results:
            result_df = pd.DataFrame(results)
            
            column_order = [
                'Website URL', 'Hotel Name', 'FAQ Page URL', 'FAQ Location',
                'Watermark Status', 'FAQ in Footer', 'FAQ Title H1 Tag',
                'FAQ Questions H2 Tag', 'FAQ Title Text', 'URL Contains FAQ',
                'Title Format Correct', 'Notes'
            ]
            
            result_df = result_df[column_order]
            
            # Save to Excel
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"improved_qseo_analysis_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\improved_qseo_analysis_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"IMPROVED Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nIMPROVED Summary Statistics:")
            print(f"- Total URLs analyzed: {len(results)}")
            print(f"- URLs with FAQ detected: {len([r for r in results if r.get('FAQ Page URL')])}")
            print(f"- URLs with FAQ on homepage: {len([r for r in results if r.get('FAQ Location') == 'homepage'])}")
            print(f"- URLs with dedicated FAQ page: {len([r for r in results if r.get('FAQ Location') == 'dedicated_page'])}")
            print(f"- URLs with FAQ title using H1: {len([r for r in results if r.get('FAQ Title H1 Tag') == 'H1'])}")
            print(f"- URLs with FAQ questions using H2: {len([r for r in results if r.get('FAQ Questions H2 Tag') == 'H2'])}")
            print(f"- URLs with watermark: {len([r for r in results if r.get('Watermark Status') == 'Yes'])}")
            print(f"- URLs with FAQ in footer: {len([r for r in results if r.get('FAQ in Footer') == 'Yes'])}")
            print(f"- URLs with correct title format: {len([r for r in results if r.get('Title Format Correct') == 'Yes'])}")
            
        else:
            print("\nNo valid URLs were analyzed.")
            
    except Exception as e:
        print(f"\nError processing the Excel file: {str(e)}")
        raise
    
    return pd.DataFrame(results) if results else pd.DataFrame()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Improved Q-SEO Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=405, help='Maximum number of URLs to process (default: 405)')
    
    args = parser.parse_args()
    
    run_improved_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
