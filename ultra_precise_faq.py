import pandas as pd
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin
import re

def ultra_precise_faq_analysis(url, hotel_name=''):
    """Ultra-precise FAQ analysis with maximum accuracy."""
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
            page.goto(url, timeout=30000)
            time.sleep(5)
            
            title = page.title()
            print(f"  Page title: {title}")
            
            # STRICT FAQ INDICATORS
            faq_indicators = [
                'faq', 'f.a.q', 'preguntas', 'questions', 'domande', 
                'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions',
                'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide',
                'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'
            ]
            
            findings = []
            
            # STEP 1: WATERMARK DETECTION FIRST
            print(f"  --- Watermark detection ---")
            
            page_text = page.text_content('body').lower()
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
            
            # STEP 2: PRECISE FAQ ELEMENT DETECTION
            print(f"  --- Precise FAQ element detection ---")
            
            # Look for FAQ elements with strict criteria
            faq_elements = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                
                // 1. FAQ headings (H1-H6) - STRICT
                const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .filter(el => {
                        const text = el.textContent.trim();
                        const textLower = text.toLowerCase();
                        const hasFaqIndicator = faqIndicators.some(indicator => textLower.includes(indicator));
                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                        const isReasonableLength = text.length > 5 && text.length < 200;
                        return hasFaqIndicator && isVisible && isReasonableLength;
                    })
                    .map(el => ({
                        text: el.textContent.trim(),
                        tagName: el.tagName.toUpperCase(),
                        id: el.id || '',
                        className: el.className || '',
                        level: parseInt(el.tagName.charAt(1))
                    }))
                    .sort((a, b) => a.level - b.level);
                
                // 2. FAQ sections with questions - STRICT
                const faqSections = Array.from(document.querySelectorAll('div, section, article, main, aside'))
                    .filter(el => {
                        const text = el.textContent.trim().toLowerCase();
                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                        const hasMultipleQuestions = (text.match(/\?/g) || []).length >= 3;
                        const hasSubstantialContent = el.textContent.length > 400;
                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                        return hasFaqIndicator && (hasMultipleQuestions || hasSubstantialContent) && isVisible;
                    })
                    .map(el => ({
                        text: el.textContent.trim().substring(0, 300),
                        tagName: el.tagName.toUpperCase(),
                        questionCount: (el.textContent.match(/\?/g) || []).length,
                        id: el.id || '',
                        className: el.className || ''
                    }));
                
                // 3. Question elements - STRICT
                const questionElements = Array.from(document.querySelectorAll('*'))
                    .filter(el => {
                        const text = el.textContent.trim();
                        const hasQuestion = text.includes('?');
                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                        const isReasonableLength = text.length > 10 && text.length < 300;
                        const isNotCookieText = !text.toLowerCase().includes('cookie');
                        return hasQuestion && isVisible && isReasonableLength && isNotCookieText;
                    })
                    .map(el => ({
                        text: el.textContent.trim(),
                        tagName: el.tagName.toUpperCase(),
                        className: el.className || ''
                    }));
                
                return {
                    faqHeadings,
                    faqSections,
                    questionElements
                };
            }""")
            
            findings.append(f"FAQ elements analysis:")
            findings.append(f"  - Headings: {len(faq_elements['faqHeadings'])}")
            findings.append(f"  - Sections: {len(faq_elements['faqSections'])}")
            findings.append(f"  - Questions: {len(faq_elements['questionElements'])}")
            
            # Log FAQ headings found
            for i, heading in enumerate(faq_elements['faqHeadings'][:3]):
                findings.append(f"    Heading {i+1}: {heading['tagName']} - {heading['text']}")
            
            # STEP 3: DETERMINE IF FAQ IS ON MAIN PAGE
            print(f"  --- Determining FAQ location ---")
            
            # STRICT criteria for FAQ on main page
            homepage_has_faq = (
                len(faq_elements['faqHeadings']) > 0 or
                len(faq_elements['faqSections']) > 0 or
                len(faq_elements['questionElements']) >= 5
            )
            
            if homepage_has_faq:
                print(f"  *** FAQ FOUND ON MAIN PAGE ***")
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = 'FAQ content found on main page'
                
                # Get best FAQ title - PRIORITIZE H1, then H2, etc.
                best_faq_title = None
                best_faq_tag = 'Not Found'
                
                if faq_elements['faqHeadings']:
                    # Sort by heading level (H1 first)
                    faq_elements['faqHeadings'].sort(key=lambda x: x['level'])
                    best_faq_title = faq_elements['faqHeadings'][0]['text']
                    best_faq_tag = faq_elements['faqHeadings'][0]['tagName']
                    findings.append(f"Best FAQ heading: {best_faq_tag} - {best_faq_title}")
                elif faq_elements['faqSections']:
                    # Look for title-like text in sections
                    for section in faq_elements['faqSections']:
                        section_text = section['text']
                        # Look for FAQ indicators at start of section
                        for indicator in faq_indicators:
                            if section_text.lower().startswith(indicator):
                                best_faq_title = section_text.split('.')[0].split('\n')[0].strip()
                                best_faq_tag = 'DIV'
                                findings.append(f"Best FAQ section title: {best_faq_title}")
                                break
                        if best_faq_title:
                            break
                
                if best_faq_title and len(best_faq_title.strip()) > 3:
                    result['FAQ Title H1 Tag'] = best_faq_tag
                    result['FAQ Title Text'] = best_faq_title
                
                if faq_elements['questionElements']:
                    result['FAQ Questions H2 Tag'] = faq_elements['questionElements'][0]['tagName']
                
            else:
                # STEP 4: SEARCH FOR DEDICATED FAQ PAGES
                print(f"  --- Searching for dedicated FAQ pages ---")
                
                # Get FAQ links with strict filtering
                faq_links = page.evaluate("""() => {
                    const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                    
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim(),
                        title: link.getAttribute('title') || '',
                        className: link.getAttribute('class') || '',
                        id: link.getAttribute('id') || '',
                        parentText: link.parentElement ? link.parentElement.textContent.trim() : ''
                    })).filter(link => {
                        const text = link.text.toLowerCase();
                        const title = link.title.toLowerCase();
                        const className = link.className.toLowerCase();
                        const id = link.id.toLowerCase();
                        const parentText = link.parentText.toLowerCase();
                        
                        const combinedText = text + ' ' + title + ' ' + className + ' ' + id + ' ' + parentText;
                        return faqIndicators.some(indicator => combinedText.includes(indicator));
                    });
                }""")
                
                findings.append(f"FAQ links found: {len(faq_links)}")
                for i, link in enumerate(faq_links[:5]):
                    findings.append(f"  Link {i+1}: '{link['text']}' -> {link['href']}")
                
                # Test FAQ links thoroughly
                verified_faq_pages = []
                
                for link in faq_links[:8]:  # Test first 8 links
                    href = link['href']
                    text = link['text']
                    
                    try:
                        print(f"    Testing: {href}")
                        response = page.request.get(href, timeout=10000)
                        if response.status == 200:
                            current_url = page.url
                            page.goto(href, timeout=15000)
                            time.sleep(3)
                            
                            # Thorough analysis of linked page
                            linked_page_analysis = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                                
                                const pageTitle = document.title.toLowerCase();
                                const pageUrl = window.location.href.toLowerCase();
                                const pageText = document.body.textContent.toLowerCase();
                                
                                const hasFaqInTitle = faqIndicators.some(indicator => pageTitle.includes(indicator));
                                const hasFaqInUrl = faqIndicators.some(indicator => pageUrl.includes(indicator));
                                const hasFaqInText = faqIndicators.some(indicator => pageText.includes(indicator));
                                
                                // FAQ headings on linked page
                                const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        return faqIndicators.some(indicator => text.includes(indicator));
                                    })
                                    .map(el => ({
                                        text: el.textContent.trim(),
                                        tagName: el.tagName.toUpperCase(),
                                        level: parseInt(el.tagName.charAt(1))
                                    }))
                                    .sort((a, b) => a.level - b.level);
                                
                                // FAQ sections on linked page
                                const faqSections = Array.from(document.querySelectorAll('div, section, article'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                                        const hasMultipleQuestions = (text.match(/\?/g) || []).length >= 3;
                                        const hasSubstantialContent = el.textContent.length > 400;
                                        return hasFaqIndicator && (hasMultipleQuestions || hasSubstantialContent);
                                    });
                                
                                // Questions on linked page
                                const questions = Array.from(document.querySelectorAll('*'))
                                    .filter(el => {
                                        const text = el.textContent.trim();
                                        const hasQuestion = text.includes('?');
                                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                        const isReasonableLength = text.length > 10 && text.length < 300;
                                        const isNotCookieText = !text.toLowerCase().includes('cookie');
                                        return hasQuestion && isVisible && isReasonableLength && isNotCookieText;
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
                            
                            findings.append(f"      Linked page analysis:")
                            findings.append(f"        - FAQ in title: {linked_page_analysis['hasFaqInTitle']}")
                            findings.append(f"        - FAQ in URL: {linked_page_analysis['hasFaqInUrl']}")
                            findings.append(f"        - FAQ in text: {linked_page_analysis['hasFaqInText']}")
                            findings.append(f"        - FAQ headings: {len(linked_page_analysis['faqHeadings'])}")
                            findings.append(f"        - FAQ sections: {linked_page_analysis['faqSections']}")
                            findings.append(f"        - Questions: {linked_page_analysis['questions']}")
                            
                            # STRICT criteria for dedicated FAQ page
                            is_dedicated_faq = (
                                linked_page_analysis['hasFaqInTitle'] or
                                linked_page_analysis['hasFaqInUrl'] or
                                (linked_page_analysis['hasFaqInText'] and 
                                 (len(linked_page_analysis['faqHeadings']) > 0 or linked_page_analysis['faqSections'] > 0))
                            )
                            
                            if is_dedicated_faq:
                                verified_faq_pages.append({
                                    'url': href,
                                    'text': text,
                                    'title': linked_page_analysis['pageTitle'],
                                    'hasFaqInTitle': linked_page_analysis['hasFaqInTitle'],
                                    'hasFaqInUrl': linked_page_analysis['hasFaqInUrl'],
                                    'faqHeadings': linked_page_analysis['faqHeadings'],
                                    'sections': linked_page_analysis['faqSections'],
                                    'questions': linked_page_analysis['questions']
                                })
                                findings.append(f"        *** DEDICATED FAQ PAGE CONFIRMED ***")
                                print(f"      *** DEDICATED FAQ PAGE CONFIRMED ***")
                            
                            page.goto(current_url)  # Go back
                            
                    except Exception as e:
                        print(f"      Error testing {href}: {str(e)}")
                        continue
                
                # STEP 5: TEST COMMON FAQ URL PATTERNS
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
                            response = page.request.get(test_url, timeout=8000)
                            if response.status == 200:
                                print(f"    Found accessible: {test_url}")
                                
                                page.goto(test_url, timeout=10000)
                                time.sleep(2)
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
                
                # STEP 6: SELECT BEST FAQ PAGE
                if verified_faq_pages:
                    # Score each FAQ page
                    for page_info in verified_faq_pages:
                        score = 0
                        if page_info['hasFaqInTitle']: score += 5
                        if page_info['hasFaqInUrl']: score += 3
                        score += page_info['sections'] * 2
                        score += min(page_info['questions'], 10)
                        if page_info['faqHeadings']: score += 3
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
                    print(f"  *** BEST FAQ PAGE SELECTED ***")
                    
                else:
                    result['Notes'] = 'No FAQ content found on main page or dedicated pages'
            
            # STEP 7: FOOTER ANALYSIS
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
            
            # STEP 8: TITLE FORMAT COMPLIANCE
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

def run_ultra_precise_analysis(input_file, max_urls=30):
    """Run ultra-precise FAQ analysis."""
    print(f"Running ULTRA-PRECISE FAQ Analysis on {max_urls} Websites")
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
            
            result = ultra_precise_faq_analysis(url, str(hotel_name) if pd.notna(hotel_name) else '')
            results.append(result)
            
            # Print summary
            print(f"\n  Summary:")
            print(f"  - FAQ Page URL: {result['FAQ Page URL'] or 'Not found'}")
            print(f"  - FAQ Location: {result['FAQ Location']}")
            print(f"  - FAQ Title: {result['FAQ Title Text']}")
            print(f"  - Watermark: {result['Watermark Status']}")
            print(f"  - Title Format Correct: {result['Title Format Correct']}")
            print(f"  - Notes: {result['Notes']}")
            
            time.sleep(2)
        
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
            output_file = f"ultra_precise_faq_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\ultra_precise_faq_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"ULTRA-PRECISE Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nULTRA-PRECISE Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Run Ultra-Precise FAQ Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=30, help='Maximum number of URLs to process (default: 30)')
    
    args = parser.parse_args()
    
    run_ultra_precise_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
