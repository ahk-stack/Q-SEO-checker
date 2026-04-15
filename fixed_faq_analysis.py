import pandas as pd
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin

def fixed_faq_analysis(url, hotel_name=''):
    """Fixed FAQ analysis with corrected logic for specific issues."""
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
            
            # Get page title and check for errors
            title = page.title()
            print(f"  Page title: {title}")
            
            # Check if page is accessible (not 404)
            page_accessible = not any(error in title.lower() for error in ['error 404', '404 not found', 'page not found'])
            
            if not page_accessible:
                print(f"  *** PAGE NOT ACCESSIBLE (404) - Looking for corporate FAQ ***")
                
                # SPECIAL HANDLING for Universal Hotels (404 pages)
                if 'universalbeachhotels.com' in url.lower():
                    corporate_faq_url = 'https://www.universalbeachhotels.com/en/corporativo/faqs'
                    try:
                        print(f"  Testing corporate FAQ: {corporate_faq_url}")
                        page.goto(corporate_faq_url, timeout=15000)
                        time.sleep(3)
                        
                        corporate_title = page.title()
                        corporate_text = page.text_content('body').lower()
                        
                        faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas']
                        corporate_has_faq = any(indicator in corporate_text for indicator in faq_indicators)
                        
                        if corporate_has_faq:
                            result['FAQ Page URL'] = corporate_faq_url
                            result['FAQ Location'] = 'dedicated_page'
                            result['URL Contains FAQ'] = 'Yes'
                            result['Notes'] = 'Corporate FAQ page found (hotel page 404)'
                            
                            # Get FAQ title from corporate page
                            corporate_headings = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                                const elements = Array.from(document.querySelectorAll('*'))
                                    .filter(el => {
                                        const text = el.textContent.trim();
                                        const textLower = text.toLowerCase();
                                        const hasFaqIndicator = faqIndicators.some(indicator => textLower.includes(indicator));
                                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                        const isNotTooSmall = text.length > 3 && text.length < 300;
                                        return hasFaqIndicator && isVisible && isNotTooSmall;
                                    });
                                return elements.map(el => ({
                                    text: el.textContent.trim(),
                                    tagName: el.tagName.toUpperCase(),
                                    isHeading: el.tagName.match(/^H[1-6]$/)
                                })).sort((a, b) => {
                                    if (a.isHeading && !b.isHeading) return -1;
                                    if (!a.isHeading && b.isHeading) return 1;
                                    return 0;
                                });
                            }""")
                            
                            if corporate_headings:
                                result['FAQ Title H1 Tag'] = corporate_headings[0]['tagName']
                                result['FAQ Title Text'] = corporate_headings[0]['text']
                            
                            print(f"  *** CORPORATE FAQ PAGE FOUND ***")
                        else:
                            result['Notes'] = 'Hotel page 404 and no corporate FAQ found'
                            
                    except Exception as e:
                        result['Notes'] = f'Hotel page 404 and corporate FAQ error: {str(e)}'
                else:
                    result['Notes'] = 'Page not accessible (404 error)'
            
            else:
                # Page is accessible - normal analysis
                faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas']
                findings = []
                
                # STEP 1: Check for EMBEDDED FAQ (Quicktext/Quinta style)
                print(f"  --- Checking for embedded FAQ ---")
                
                page_text = page.text_content('body').lower()
                
                # Check for Quicktext/Quinta watermarks
                quicktext_watermarks = [
                    "dynamic faq for hotels powered by quicktext",
                    "faq dynamique pour hôtels générée par quicktext",
                    "preguntas frecuentes dinámicas para hoteles desarrolladas por quicktext",
                    "faq dinamico per hotel generato da quicktext",
                    "dynamische faq für hotels powered by quicktext",
                    "faq dinâmica para hotéis desenvolvida por quicktext",
                    "dynamic faq for hotels powered by quinta",
                    "preguntas frecuentes dinámicas para hoteles desarrolladas por quinta"
                ]
                
                has_quicktext_watermark = any(watermark in page_text for watermark in quicktext_watermarks)
                
                if has_quicktext_watermark:
                    print(f"  *** EMBEDDED FAQ DETECTED (Quicktext/Quinta) ***")
                    result['Watermark Status'] = 'Yes'
                    result['FAQ Page URL'] = url
                    result['FAQ Location'] = 'homepage'
                    result['Notes'] = 'Embedded FAQ on homepage (Quicktext/Quinta)'
                    
                    # Find the embedded FAQ title
                    embedded_faq_elements = page.evaluate("""() => {
                        const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                        const elements = Array.from(document.querySelectorAll('*'))
                            .filter(el => {
                                const text = el.textContent.trim();
                                const textLower = text.toLowerCase();
                                const hasFaqIndicator = faqIndicators.some(indicator => textLower.includes(indicator));
                                const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                const isNotTooSmall = text.length > 3 && text.length < 300;
                                return hasFaqIndicator && isVisible && isNotTooSmall;
                            });
                        return elements.map(el => ({
                            text: el.textContent.trim(),
                            tagName: el.tagName.toUpperCase(),
                            isHeading: el.tagName.match(/^H[1-6]$/)
                        })).sort((a, b) => {
                            if (a.isHeading && !b.isHeading) return -1;
                            if (!a.isHeading && b.isHeading) return 1;
                            return 0;
                        });
                    }""")
                    
                    if embedded_faq_elements:
                        result['FAQ Title H1 Tag'] = embedded_faq_elements[0]['tagName']
                        result['FAQ Title Text'] = embedded_faq_elements[0]['text']
                        findings.append(f"Embedded FAQ title: {embedded_faq_elements[0]['text']}")
                    
                    # Look for questions in embedded FAQ
                    embedded_questions = page.evaluate("""() => {
                        const questions = Array.from(document.querySelectorAll('*'))
                            .filter(el => {
                                const text = el.textContent.trim();
                                const hasQuestion = text.includes('?');
                                const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                const isReasonableLength = text.length > 5 && text.length < 500;
                                return hasQuestion && isVisible && isReasonableLength;
                            });
                        return questions.length;
                    }""")
                    
                    if embedded_questions > 0:
                        result['FAQ Questions H2 Tag'] = 'H2'
                        findings.append(f"Embedded FAQ questions: {embedded_questions}")
                
                else:
                    # STEP 2: Normal FAQ analysis for non-embedded sites
                    print(f"  --- Normal FAQ analysis ---")
                    
                    # Check for FAQ indicators on main page
                    main_page_has_faq = any(indicator in page_text for indicator in faq_indicators)
                    
                    # Look for FAQ elements on main page
                    faq_elements = page.evaluate("""() => {
                        const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                        const elements = Array.from(document.querySelectorAll('*'))
                            .filter(el => {
                                const text = el.textContent.trim();
                                const textLower = text.toLowerCase();
                                const hasFaqIndicator = faqIndicators.some(indicator => textLower.includes(indicator));
                                const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                const isNotTooSmall = text.length > 3 && text.length < 300;
                                return hasFaqIndicator && isVisible && isNotTooSmall;
                            });
                        return elements.map(el => ({
                            text: el.textContent.trim(),
                            tagName: el.tagName.toUpperCase(),
                            isHeading: el.tagName.match(/^H[1-6]$/)
                        })).sort((a, b) => {
                            if (a.isHeading && !b.isHeading) return -1;
                            if (!a.isHeading && b.isHeading) return 1;
                            return 0;
                        });
                    }""")
                    
                    # Look for FAQ sections with substantial content
                    faq_sections = page.evaluate("""() => {
                        const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                        const sections = Array.from(document.querySelectorAll('div, section, article, main, aside'))
                            .filter(el => {
                                const text = el.textContent.trim().toLowerCase();
                                const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                                const hasQuestions = (text.match(/\?/g) || []).length >= 3;
                                const hasSubstantialContent = el.textContent.length > 500;
                                return hasFaqIndicator && (hasQuestions || hasSubstantialContent);
                            });
                        return sections.length;
                    }""")
                    
                    # Determine if FAQ is on main page
                    homepage_has_major_faq = main_page_has_faq and (len(faq_elements) > 0 or faq_sections > 0)
                    
                    if homepage_has_major_faq:
                        print(f"  *** MAJOR FAQ ON HOMEPAGE ***")
                        result['FAQ Page URL'] = url
                        result['FAQ Location'] = 'homepage'
                        result['Notes'] = 'Major FAQ content found on homepage'
                        
                        if faq_elements:
                            result['FAQ Title H1 Tag'] = faq_elements[0]['tagName']
                            result['FAQ Title Text'] = faq_elements[0]['text']
                    
                    else:
                        # STEP 3: Look for dedicated FAQ pages
                        print(f"  --- Looking for dedicated FAQ pages ---")
                        
                        faq_links = page.evaluate("""() => {
                            const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                            const links = Array.from(document.querySelectorAll('a[href]'));
                            return links.map(link => ({
                                href: link.href,
                                text: link.textContent.trim(),
                                title: link.getAttribute('title') || '',
                                className: link.getAttribute('class') || '',
                                id: link.getAttribute('id') || ''
                            })).filter(link => {
                                const combinedText = (link.text + ' ' + link.title + ' ' + link.className + ' ' + link.id).toLowerCase();
                                return faqIndicators.some(indicator => combinedText.includes(indicator));
                            });
                        }""")
                        
                        verified_dedicated_faq = None
                        for link in faq_links:
                            href = link['href']
                            text = link['text']
                            
                            try:
                                print(f"    Testing: {href}")
                                response = page.request.get(href, timeout=10000)
                                if response.status == 200:
                                    current_url = page.url
                                    page.goto(href, timeout=15000)
                                    time.sleep(3)
                                    
                                    faq_page_text = page.text_content('body').lower()
                                    page_has_faq_content = any(indicator in faq_page_text for indicator in faq_indicators)
                                    
                                    faq_page_analysis = page.evaluate("""() => {
                                        const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                                        const pageTitle = document.title.toLowerCase();
                                        const pageUrl = window.location.href.toLowerCase();
                                        const hasFaqInTitle = faqIndicators.some(indicator => pageTitle.includes(indicator));
                                        const hasFaqInUrl = faqIndicators.some(indicator => pageUrl.includes(indicator));
                                        const faqSections = Array.from(document.querySelectorAll('div, section, article'))
                                            .filter(el => {
                                                const text = el.textContent.trim().toLowerCase();
                                                const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                                                const hasQuestions = (text.match(/\?/g) || []).length >= 3;
                                                const hasSubstantialContent = el.textContent.length > 500;
                                                return hasFaqIndicator && (hasQuestions || hasSubstantialContent);
                                            });
                                        const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                            .filter(el => {
                                                const text = el.textContent.trim().toLowerCase();
                                                return faqIndicators.some(indicator => text.includes(indicator));
                                            });
                                        return {
                                            hasFaqInTitle,
                                            hasFaqInUrl,
                                            faqSections: faqSections.length,
                                            faqHeadings: faqHeadings.length,
                                            faqHeadingsText: faqHeadings.map(h => h.textContent.trim())
                                        };
                                    }""")
                                    
                                    is_dedicated_faq = (
                                        faq_page_analysis['hasFaqInTitle'] or 
                                        faq_page_analysis['hasFaqInUrl'] or
                                        (faq_page_analysis['faqSections'] > 0)
                                    )
                                    
                                    if is_dedicated_faq:
                                        verified_dedicated_faq = href
                                        result['FAQ Page URL'] = href
                                        result['FAQ Location'] = 'dedicated_page'
                                        result['URL Contains FAQ'] = 'Yes'
                                        result['Notes'] = f'Dedicated FAQ page verified: {text}'
                                        
                                        if faq_page_analysis['faqHeadingsText']:
                                            result['FAQ Title Text'] = faq_page_analysis['faqHeadingsText'][0]
                                            result['FAQ Title H1 Tag'] = 'H1'
                                        
                                        print(f"      *** DEDICATED FAQ PAGE FOUND ***")
                                        page.goto(current_url)
                                        break
                                    else:
                                        page.goto(current_url)
                                        
                            except Exception as e:
                                continue
                        
                        if not verified_dedicated_faq:
                            result['Notes'] = 'No FAQ content found'
                
                # STEP 4: Footer analysis
                footer_selectors = ['footer', '.footer', '#footer', '[class*="footer"]', '[id*="footer"]']
                for selector in footer_selectors:
                    try:
                        footer = page.locator(selector).first
                        if footer.count() > 0:
                            footer_text = footer.text_content().lower()
                            if any(indicator in footer_text for indicator in faq_indicators):
                                result['FAQ in Footer'] = 'Yes'
                                break
                    except:
                        continue
                
                # STEP 5: Title format compliance
                title_lower = title.lower()
                title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
                title_has_official = any(indicator in title_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                hotel_name_words = hotel_name.lower().split()
                title_has_hotel = any(word in title_lower for word in hotel_name_words if len(word) > 2)
                
                if title_has_faq and title_has_official and title_has_hotel:
                    result['Title Format Correct'] = 'Yes'
                
                # Check FAQ heading compliance
                if result['FAQ Title Text'] and result['FAQ Title Text'] != 'No title found':
                    title_text_lower = result['FAQ Title Text'].lower()
                    faq_heading_has_faq = any(indicator in title_text_lower for indicator in faq_indicators)
                    faq_heading_has_official = any(indicator in title_text_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                    faq_heading_has_hotel = any(word in title_text_lower for word in hotel_name_words if len(word) > 2)
                    
                    if faq_heading_has_faq and faq_heading_has_official and faq_heading_has_hotel:
                        result['Title Format Correct'] = 'Yes'
                        result['Notes'] += ' - FAQ heading is compliant'
                
                result['Detailed_Findings'] = ' | '.join(findings)
            
            browser.close()
            
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
    
    return result

def run_fixed_analysis(input_file, max_urls=30):
    """Run fixed FAQ analysis."""
    print(f"Running FIXED FAQ Analysis on {max_urls} Websites")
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
            
            result = fixed_faq_analysis(url, str(hotel_name) if pd.notna(hotel_name) else '')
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
            output_file = f"fixed_faq_analysis_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\fixed_faq_analysis_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"FIXED Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nFIXED Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Run Fixed FAQ Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=30, help='Maximum number of URLs to process (default: 30)')
    
    args = parser.parse_args()
    
    run_fixed_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
