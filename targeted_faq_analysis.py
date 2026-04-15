import pandas as pd
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin

def targeted_faq_analysis(url, hotel_name=''):
    """Targeted FAQ analysis with proper FAQ page checking."""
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
        'Notes': '',
        'Detailed_Findings': ''
    }
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            print(f"  Loading: {url}")
            page.goto(url, timeout=45000)
            time.sleep(8)
            
            title = page.title()
            print(f"  Page title: {title}")
            
            # Check for 404 error
            page_text = page.text_content('body').lower()
            error_indicators = ['error 404', '404 not found', 'page not found', 'page introuvable', 'seite nicht gefunden']
            is_404 = any(error in page_text for error in error_indicators)
            
            if is_404:
                result['Notes'] = 'Page returns 404 error'
                print(f"  *** 404 ERROR PAGE ***")
                browser.close()
                return result
            
            # FAQ indicators
            faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas']
            
            findings = []
            
            # STEP 1: Check for watermarks
            watermark_texts = [
                "dynamic faq for hotels powered by quicktext",
                "faq dynamique pour hôtels générée par quicktext",
                "preguntas frecuentes dinámicas para hoteles desarrolladas por quicktext",
                "faq dinamico per hotel generato da quicktext",
                "dynamische faq für hotels powered by quicktext",
                "faq dinâmica para hotéis desenvolvida por quicktext",
                "dynamic faq for hotels powered by quinta",
                "preguntas frecuentes dinámicas para hoteles desarrolladas por quinta"
            ]
            
            has_watermark = any(watermark in page_text for watermark in watermark_texts)
            if has_watermark:
                result['Watermark Status'] = 'Yes'
                findings.append("Watermark detected: Quicktext/Quinta")
                print(f"  *** WATERMARK DETECTED ***")
            
            # STEP 2: Check for FAQ content on main page
            print(f"  --- Checking main page for FAQ content ---")
            
            # Look for FAQ headings
            faq_headings = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                const headings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'));
                return headings.filter(el => {
                    const text = el.textContent.trim().toLowerCase();
                    return faqIndicators.some(indicator => text.includes(indicator)) && 
                           el.offsetWidth > 0 && el.offsetHeight > 0 &&
                           !text.includes('cookie') && !text.includes('consent');
                }).map(el => ({
                    text: el.textContent.trim(),
                    tagName: el.tagName.toUpperCase(),
                    level: parseInt(el.tagName.charAt(1))
                })).sort((a, b) => a.level - b.level);
            }""")
            
            # Look for FAQ sections
            faq_sections = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                const sections = Array.from(document.querySelectorAll('div, section, article'));
                return sections.filter(el => {
                    const text = el.textContent.trim().toLowerCase();
                    return faqIndicators.some(indicator => text.includes(indicator)) &&
                           (text.match(/\?/g) || []).length >= 3 &&
                           el.offsetWidth > 0 && el.offsetHeight > 0 &&
                           !text.includes('cookie') && !text.includes('consent');
                }).map(el => ({
                    text: el.textContent.trim().substring(0, 300),
                    questionCount: (el.textContent.match(/\?/g) || []).length
                }));
            }""")
            
            # Look for questions
            questions = page.evaluate("""() => {
                const elements = Array.from(document.querySelectorAll('*'));
                return elements.filter(el => {
                    const text = el.textContent.trim();
                    return text.includes('?') && 
                           el.offsetWidth > 0 && el.offsetHeight > 0 &&
                           text.length > 10 && text.length < 400 &&
                           !text.toLowerCase().includes('cookie') && !text.toLowerCase().includes('consent');
                }).map(el => el.textContent.trim());
            }""")
            
            findings.append(f"Main page analysis:")
            findings.append(f"  - FAQ headings: {len(faq_headings)}")
            findings.append(f"  - FAQ sections: {len(faq_sections)}")
            findings.append(f"  - Questions: {len(questions)}")
            
            # Log FAQ headings found
            for i, heading in enumerate(faq_headings[:3]):
                findings.append(f"    FAQ heading {i+1}: {heading['tagName']} - {heading['text']}")
            
            # Determine if FAQ is on main page
            homepage_has_faq = (
                len(faq_headings) > 0 or 
                len(faq_sections) > 0 or 
                len(questions) >= 5
            )
            
            if homepage_has_faq:
                print(f"  *** FAQ FOUND ON MAIN PAGE ***")
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = 'FAQ content found on main page'
                
                # Get best FAQ title
                if faq_headings:
                    best_heading = faq_headings[0]
                    result['FAQ Title H1 Tag'] = best_heading['tagName']
                    result['FAQ Title Text'] = best_heading['text']
                    findings.append(f"FAQ title: {best_heading['text']}")
                
                if questions:
                    result['FAQ Questions H2 Tag'] = 'H2'
                
            else:
                # STEP 3: Look for FAQ links and test them
                print(f"  --- Looking for FAQ links ---")
                
                # Get all links that might lead to FAQ
                faq_links = page.evaluate("""() => {
                    const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim(),
                        title: link.getAttribute('title') || '',
                        className: link.getAttribute('class') || ''
                    })).filter(link => {
                        const combinedText = (link.text + ' ' + link.title + ' ' + link.className).toLowerCase();
                        return faqIndicators.some(indicator => combinedText.includes(indicator));
                    });
                }""")
                
                findings.append(f"FAQ links found: {len(faq_links)}")
                for i, link in enumerate(faq_links[:5]):
                    findings.append(f"  Link {i+1}: '{link['text']}' -> {link['href']}")
                
                # Test FAQ links
                verified_faq_pages = []
                
                for link in faq_links[:10]:  # Test first 10 links
                    href = link['href']
                    text = link['text']
                    
                    try:
                        print(f"    Testing: {href}")
                        response = page.request.get(href, timeout=15000)
                        if response.status == 200:
                            current_url = page.url
                            page.goto(href, timeout=20000)
                            time.sleep(8)
                            
                            # Check if this is a real FAQ page
                            faq_page_analysis = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                                
                                const pageTitle = document.title.toLowerCase();
                                const pageUrl = window.location.href.toLowerCase();
                                const pageText = document.body.textContent.toLowerCase();
                                
                                const hasFaqInTitle = faqIndicators.some(indicator => pageTitle.includes(indicator));
                                const hasFaqInUrl = faqIndicators.some(indicator => pageUrl.includes(indicator));
                                const hasFaqInText = faqIndicators.some(indicator => pageText.includes(indicator));
                                
                                // FAQ headings on this page
                                const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        return faqIndicators.some(indicator => text.includes(indicator)) &&
                                               el.offsetWidth > 0 && el.offsetHeight > 0 &&
                                               !text.includes('cookie') && !text.includes('consent');
                                    })
                                    .map(el => ({
                                        text: el.textContent.trim(),
                                        tagName: el.tagName.toUpperCase(),
                                        level: parseInt(el.tagName.charAt(1))
                                    }))
                                    .sort((a, b) => a.level - b.level);
                                
                                // FAQ sections on this page
                                const faqSections = Array.from(document.querySelectorAll('div, section, article'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        return faqIndicators.some(indicator => text.includes(indicator)) &&
                                               (text.match(/\?/g) || []).length >= 3 &&
                                               el.offsetWidth > 0 && el.offsetHeight > 0 &&
                                               !text.includes('cookie') && !text.includes('consent');
                                    });
                                
                                // Questions on this page
                                const questions = Array.from(document.querySelectorAll('*'))
                                    .filter(el => {
                                        const text = el.textContent.trim();
                                        return text.includes('?') && 
                                               el.offsetWidth > 0 && el.offsetHeight > 0 &&
                                               text.length > 10 && text.length < 400 &&
                                               !text.toLowerCase().includes('cookie') && !text.toLowerCase().includes('consent');
                                    });
                                
                                return {
                                    hasFaqInTitle,
                                    hasFaqInUrl,
                                    hasFaqInText,
                                    faqHeadings,
                                    faqSections: faqSections.length,
                                    questions: questions.length,
                                    pageTitle: document.title
                                };
                            }""")
                            
                            findings.append(f"      Page analysis:")
                            findings.append(f"        - FAQ in title: {faq_page_analysis['hasFaqInTitle']}")
                            findings.append(f"        - FAQ in URL: {faq_page_analysis['hasFaqInUrl']}")
                            findings.append(f"        - FAQ in text: {faq_page_analysis['hasFaqInText']}")
                            findings.append(f"        - FAQ headings: {len(faq_page_analysis['faqHeadings'])}")
                            findings.append(f"        - FAQ sections: {faq_page_analysis['faqSections']}")
                            findings.append(f"        - Questions: {faq_page_analysis['questions']}")
                            
                            # Determine if this is a real FAQ page
                            is_real_faq_page = (
                                faq_page_analysis['hasFaqInTitle'] or
                                faq_page_analysis['hasFaqInUrl'] or
                                (faq_page_analysis['hasFaqInText'] and 
                                 (len(faq_page_analysis['faqHeadings']) > 0 or faq_page_analysis['faqSections'] > 0))
                            )
                            
                            if is_real_faq_page:
                                verified_faq_pages.append({
                                    'url': href,
                                    'text': text,
                                    'title': faq_page_analysis['pageTitle'],
                                    'hasFaqInTitle': faq_page_analysis['hasFaqInTitle'],
                                    'hasFaqInUrl': faq_page_analysis['hasFaqInUrl'],
                                    'faqHeadings': faq_page_analysis['faqHeadings'],
                                    'sections': faq_page_analysis['faqSections'],
                                    'questions': faq_page_analysis['questions']
                                })
                                findings.append(f"        *** REAL FAQ PAGE CONFIRMED ***")
                                print(f"      *** REAL FAQ PAGE CONFIRMED ***")
                            
                            page.goto(current_url)  # Go back
                            
                    except Exception as e:
                        print(f"      Error testing {href}: {str(e)}")
                        continue
                
                # STEP 4: Test common FAQ URL patterns
                if not verified_faq_pages:
                    print(f"  --- Testing common FAQ URL patterns ---")
                    
                    base_url = urlparse(url).scheme + "://" + urlparse(url).netloc
                    common_patterns = [
                        '/faq', '/faqs', '/faq/', '/faqs/',
                        '/preguntas-frecuentes', '/preguntas', '/preguntas/',
                        '/questions', '/questions/', '/help', '/help/',
                        '/support', '/support/', '/aide', '/hilfe', '/ajuda'
                    ]
                    
                    for pattern in common_patterns:
                        test_url = urljoin(base_url, pattern)
                        try:
                            response = page.request.get(test_url, timeout=10000)
                            if response.status == 200:
                                print(f"    Found accessible: {test_url}")
                                
                                page.goto(test_url, timeout=15000)
                                time.sleep(5)
                                
                                quick_text = page.text_content('body').lower()
                                quick_has_faq = any(indicator in quick_text for indicator in faq_indicators)
                                
                                if quick_has_faq:
                                    verified_faq_pages.append({
                                        'url': test_url,
                                        'text': f"Direct pattern: {pattern}",
                                        'title': page.title(),
                                        'hasFaqInTitle': any(indicator in page.title().lower() for indicator in faq_indicators),
                                        'hasFaqInUrl': True,
                                        'faqHeadings': [],
                                        'sections': 0,
                                        'questions': 0
                                    })
                                    findings.append(f"        *** FAQ PAGE FOUND VIA PATTERN ***")
                                
                                page.goto(url)  # Go back
                        except:
                            continue
                
                # STEP 5: Select best FAQ page
                if verified_faq_pages:
                    # Score each FAQ page
                    for page_info in verified_faq_pages:
                        score = 0
                        if page_info['hasFaqInTitle']: score += 10
                        if page_info['hasFaqInUrl']: score += 8
                        score += page_info['sections'] * 3
                        score += min(page_info['questions'], 15)
                        if page_info['faqHeadings']: score += 5
                        page_info['score'] = score
                    
                    # Select best page
                    best_page = max(verified_faq_pages, key=lambda x: x['score'])
                    
                    result['FAQ Page URL'] = best_page['url']
                    result['FAQ Location'] = 'dedicated_page'
                    result['URL Contains FAQ'] = 'Yes'
                    result['Notes'] = f"Dedicated FAQ page: {best_page['text']} (score: {best_page['score']})"
                    
                    # Get title from best page
                    if best_page['faqHeadings']:
                        best_page['faqHeadings'].sort(key=lambda x: x.get('level', 999))
                        result['FAQ Title Text'] = best_page['faqHeadings'][0]['text']
                        result['FAQ Title H1 Tag'] = best_page['faqHeadings'][0]['tagName']
                    
                    findings.append(f"Best FAQ page: {best_page['url']} (score: {best_page['score']})")
                    print(f"  *** BEST DEDICATED FAQ PAGE SELECTED ***")
                    
                else:
                    result['Notes'] = 'No FAQ content found on main page or dedicated pages'
            
            # STEP 6: Footer analysis
            print(f"  --- Footer analysis ---")
            footer_selectors = ['footer', '.footer', '#footer', '[class*="footer"]', '[id*="footer"]']
            for selector in footer_selectors:
                try:
                    footer = page.locator(selector).first
                    if footer.count() > 0:
                        footer_text = footer.text_content().lower()
                        if any(indicator in footer_text for indicator in faq_indicators):
                            result['FAQ in Footer'] = 'Yes'
                            findings.append(f"FAQ found in footer: {selector}")
                            print(f"  FAQ found in footer: {selector}")
                            break
                except:
                    continue
            
            # STEP 7: Title format compliance
            print(f"  --- Title format compliance ---")
            title_lower = title.lower()
            title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
            title_has_official = any(indicator in title_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell', 'site officiel', 'sitio oficial'])
            
            # Check hotel name in title
            hotel_name_words = [word.lower() for word in hotel_name.split() if len(word) > 2]
            title_has_hotel = any(word in title_lower for word in hotel_name_words)
            
            findings.append(f"Title analysis:")
            findings.append(f"  - Has FAQ: {title_has_faq}")
            findings.append(f"  - Has official: {title_has_official}")
            findings.append(f"  - Has hotel name: {title_has_hotel}")
            
            if title_has_faq and title_has_official and title_has_hotel:
                result['Title Format Correct'] = 'Yes'
                findings.append("*** Page title is COMPLIANT ***")
                print(f"  *** PAGE TITLE IS COMPLIANT ***")
            
            # Check FAQ heading compliance
            if result['FAQ Title Text'] and result['FAQ Title Text'] != 'No title found':
                title_text_lower = result['FAQ Title Text'].lower()
                faq_heading_has_faq = any(indicator in title_text_lower for indicator in faq_indicators)
                faq_heading_has_official = any(indicator in title_text_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell', 'site officiel', 'sitio oficial'])
                faq_heading_has_hotel = any(word in title_text_lower for word in hotel_name_words)
                
                findings.append(f"FAQ heading analysis:")
                findings.append(f"  - Has FAQ: {faq_heading_has_faq}")
                findings.append(f"  - Has official: {faq_heading_has_official}")
                findings.append(f"  - Has hotel name: {faq_heading_has_hotel}")
                
                if faq_heading_has_faq and faq_heading_has_official and faq_heading_has_hotel:
                    result['Title Format Correct'] = 'Yes'
                    result['Notes'] += ' - FAQ heading is compliant'
                    findings.append("*** FAQ heading is COMPLIANT ***")
                    print(f"  *** FAQ HEADING IS COMPLIANT ***")
            
            result['Detailed_Findings'] = ' | '.join(findings)
            browser.close()
            
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
        result['Detailed_Findings'] = f"Error: {str(e)}"
    
    return result

def run_targeted_analysis(input_file, max_urls=30):
    """Run targeted FAQ analysis."""
    print(f"Running TARGETED FAQ Analysis on {max_urls} Websites")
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
            
            result = targeted_faq_analysis(url, str(hotel_name) if pd.notna(hotel_name) else '')
            results.append(result)
            
            # Print summary
            print(f"\n  Summary:")
            print(f"  - FAQ Page URL: {result['FAQ Page URL'] or 'Not found'}")
            print(f"  - FAQ Location: {result['FAQ Location']}")
            print(f"  - FAQ Title: {result['FAQ Title Text']}")
            print(f"  - Watermark: {result['Watermark Status']}")
            print(f"  - Title Format Correct: {result['Title Format Correct']}")
            print(f"  - Notes: {result['Notes']}")
            
            time.sleep(3)
        
        # Create DataFrame and save
        if results:
            result_df = pd.DataFrame(results)
            
            column_order = [
                'Website URL', 'Hotel Name', 'FAQ Page URL', 'FAQ Location',
                'Watermark Status', 'FAQ in Footer', 'FAQ Title H1 Tag',
                'FAQ Questions H2 Tag', 'FAQ Title Text', 'URL Contains FAQ',
                'Title Format Correct', 'Notes', 'Detailed_Findings'
            ]
            
            result_df = result_df[column_order]
            
            # Save to Excel
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"targeted_faq_analysis_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\targeted_faq_analysis_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"TARGETED Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nTARGETED Summary Statistics:")
            print(f"- Total URLs analyzed: {len(results)}")
            print(f"- URLs with FAQ detected: {len([r for r in results if r.get('FAQ Page URL')])}")
            print(f"- URLs with FAQ on homepage: {len([r for r in results if r.get('FAQ Location') == 'homepage'])}")
            print(f"- URLs with dedicated FAQ page: {len([r for r in results if r.get('FAQ Location') == 'dedicated_page'])}")
            print(f"- URLs with FAQ title using H1: {len([r for r in results if r.get('FAQ Title H1 Tag') == 'H1'])}")
            print(f"- URLs with FAQ questions using H2: {len([r for r in results if r.get('FAQ Questions H2 Tag') == 'H2'])}")
            print(f"- URLs with watermark: {len([r for r in results if r.get('Watermark Status') == 'Yes'])}")
            print(f"- URLs with FAQ in footer: {len([r for r in results if r.get('FAQ in Footer') == 'Yes'])}")
            print(f"- URLs with correct title format: {len([r for r in results if r.get('Title Format Correct') == 'Yes'])}")
            print(f"- URLs with FAQ titles found: {len([r for r in results if r.get('FAQ Title Text') and r.get('FAQ Title Text') != 'No title found'])}")
            
        else:
            print("\nNo valid URLs were analyzed.")
            
    except Exception as e:
        print(f"\nError processing the Excel file: {str(e)}")
        raise
    
    return pd.DataFrame(results) if results else pd.DataFrame()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Targeted FAQ Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=30, help='Maximum number of URLs to process (default: 30)')
    
    args = parser.parse_args()
    
    run_targeted_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
