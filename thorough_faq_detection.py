import pandas as pd
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin

def thorough_faq_analysis(url, hotel_name=''):
    """Thorough FAQ analysis with comprehensive detection."""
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
            time.sleep(3)
            
            # Get page title
            title = page.title()
            print(f"  Page title: {title}")
            
            # Get page content
            page_text = page.text_content('body').lower()
            
            # COMPREHENSIVE FAQ INDICATORS
            faq_indicators = [
                'faq', 'f.a.q', 'preguntas', 'questions', 'domande', 
                'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions',
                'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide',
                'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'
            ]
            
            findings = []
            
            # STEP 1: COMPREHENSIVE MAIN PAGE ANALYSIS
            print(f"  --- Comprehensive main page analysis ---")
            
            # Check for FAQ indicators in page text
            main_page_has_faq = any(indicator in page_text for indicator in faq_indicators)
            findings.append(f"Page has FAQ indicators: {main_page_has_faq}")
            
            # Look for questions (headings with ?)
            question_headings = page.evaluate("""() => {
                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .filter(el => el.textContent.includes('?'));
                return questions.map(q => ({
                    text: q.textContent.trim(),
                    tagName: q.tagName.toUpperCase()
                }));
            }""")
            
            findings.append(f"Questions found: {len(question_headings)}")
            for q in question_headings[:3]:
                findings.append(f"  - {q['tagName']}: {q['text']}")
            
            # Look for FAQ headings with comprehensive indicators
            faq_headings_main = page.evaluate("""() => {
                const headings = [];
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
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
            
            findings.append(f"FAQ headings found: {len(faq_headings_main)}")
            for h in faq_headings_main:
                findings.append(f"  - {h['tagName']}: {h['text']}")
            
            # Look for FAQ content in other elements (divs, sections, etc.)
            faq_content_elements = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                const elements = Array.from(document.querySelectorAll('div, section, article, p, span'))
                    .filter(el => {
                        const text = el.textContent.trim().toLowerCase();
                        return faqIndicators.some(indicator => text.includes(indicator)) && 
                               el.textContent.length > 50 && el.textContent.length < 500;
                    });
                return elements.map(el => ({
                    text: el.textContent.trim().substring(0, 100),
                    tagName: el.tagName.toUpperCase()
                }));
            }""")
            
            findings.append(f"FAQ content elements: {len(faq_content_elements)}")
            for elem in faq_content_elements[:2]:
                findings.append(f"  - {elem['tagName']}: {elem['text']}...")
            
            # Check for FAQ sections
            faq_sections = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                const sections = Array.from(document.querySelectorAll('div, section, article'))
                    .filter(el => {
                        const text = el.textContent.trim().toLowerCase();
                        return faqIndicators.some(indicator => text.includes(indicator)) && 
                               el.textContent.length > 200;
                    });
                return sections.map(el => ({
                    text: el.textContent.trim().substring(0, 150),
                    tagName: el.tagName.toUpperCase(),
                    id: el.id || '',
                    className: el.className || ''
                }));
            }""")
            
            findings.append(f"FAQ sections: {len(faq_sections)}")
            for section in faq_sections[:2]:
                findings.append(f"  - {section['tagName']} (id: {section['id']}, class: {section['className']}): {section['text']}...")
            
            # If FAQ found on main page
            if main_page_has_faq and (question_headings or faq_headings_main or faq_content_elements or faq_sections):
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = 'FAQ content found on main page'
                
                if faq_headings_main:
                    result['FAQ Title H1 Tag'] = faq_headings_main[0]['tagName']
                    result['FAQ Title Text'] = faq_headings_main[0]['text']
                
                if question_headings:
                    result['FAQ Questions H2 Tag'] = question_headings[0]['tagName']
                
                findings.append("*** CONFIRMED: FAQ on main page ***")
                print(f"  *** CONFIRMED: FAQ on main page ***")
                
            else:
                # STEP 2: COMPREHENSIVE LINK ANALYSIS
                print(f"  --- Comprehensive link analysis ---")
                
                # Get ALL links with more comprehensive text analysis
                links = page.evaluate("""() => {
                    const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim().toLowerCase(),
                        title: link.getAttribute('title') || '',
                        className: link.getAttribute('class') || '',
                        id: link.getAttribute('id') || ''
                    })).filter(link => {
                        const combinedText = link.text + ' ' + link.title + ' ' + link.className + ' ' + link.id;
                        return faqIndicators.some(indicator => combinedText.includes(indicator));
                    });
                }""")
                
                findings.append(f"Potential FAQ links found: {len(links)}")
                for link in links[:5]:
                    findings.append(f"  - '{link['text']}' -> {link['href']}")
                
                # Test each potential FAQ link
                verified_faq_page = None
                for link in links:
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
                            
                            # Comprehensive FAQ page analysis
                            faq_page_text = page.text_content('body').lower()
                            page_has_faq_content = any(indicator in faq_page_text for indicator in faq_indicators)
                            
                            # Look for questions on this page
                            page_questions = page.evaluate("""() => {
                                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => el.textContent.includes('?'));
                                return questions.length;
                            }""")
                            
                            # Look for FAQ headings on this page
                            page_faq_headings = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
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
                            
                            findings.append(f"      Page has FAQ content: {page_has_faq_content}")
                            findings.append(f"      Questions on page: {page_questions}")
                            findings.append(f"      FAQ headings on page: {len(page_faq_headings)}")
                            
                            if page_has_faq_content or page_questions > 0 or page_faq_headings:
                                # This is a real FAQ page
                                verified_faq_page = href
                                result['FAQ Page URL'] = href
                                result['FAQ Location'] = 'dedicated_page'
                                result['URL Contains FAQ'] = 'Yes'
                                result['Notes'] = f'Dedicated FAQ page verified: {text}'
                                
                                findings.append(f"      *** CONFIRMED: Real FAQ page found! ***")
                                print(f"      *** CONFIRMED: Real FAQ page found! ***")
                                
                                # Analyze headings on FAQ page
                                if page_faq_headings:
                                    result['FAQ Title H1 Tag'] = page_faq_headings[0]['tagName']
                                    result['FAQ Title Text'] = page_faq_headings[0]['text']
                                    findings.append(f"      FAQ Title: {page_faq_headings[0]['text']}")
                                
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
                        findings.append(f"      Error checking {href}: {str(e)}")
                        continue
                
                if not verified_faq_page:
                    findings.append("No verified FAQ page found")
                    result['Notes'] = 'No FAQ content found on main page or dedicated pages'
            
            # STEP 3: COMPREHENSIVE FOOTER ANALYSIS
            print(f"  --- Comprehensive footer analysis ---")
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
            
            # STEP 4: WATERMARK DETECTION
            print(f"  --- Watermark detection ---")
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
                    findings.append(f"Watermark detected: {watermark}")
                    print(f"  Watermark detected: {watermark}")
                    break
            
            # STEP 5: TITLE FORMAT COMPLIANCE
            print(f"  --- Title format compliance ---")
            title_lower = title.lower()
            title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
            title_has_official = any(indicator in title_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
            
            # Check hotel name in title
            hotel_name_words = hotel_name.lower().split()
            title_has_hotel = any(word in title_lower for word in hotel_name_words if len(word) > 2)
            
            findings.append(f"Title has FAQ: {title_has_faq}")
            findings.append(f"Title has official: {title_has_official}")
            findings.append(f"Title has hotel name: {title_has_hotel}")
            
            if title_has_faq and title_has_official and title_has_hotel:
                result['Title Format Correct'] = 'Yes'
                findings.append("*** Title is COMPLIANT ***")
                print(f"  *** Title is COMPLIANT ***")
            
            # Special case: Check FAQ heading for compliance
            if result['FAQ Title Text'] and result['FAQ Title Text'] != 'No title found':
                title_text_lower = result['FAQ Title Text'].lower()
                faq_heading_has_faq = any(indicator in title_text_lower for indicator in faq_indicators)
                faq_heading_has_official = any(indicator in title_text_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                faq_heading_has_hotel = any(word in title_text_lower for word in hotel_name_words if len(word) > 2)
                
                findings.append(f"FAQ heading has FAQ: {faq_heading_has_faq}")
                findings.append(f"FAQ heading has official: {faq_heading_has_official}")
                findings.append(f"FAQ heading has hotel name: {faq_heading_has_hotel}")
                
                if faq_heading_has_faq and faq_heading_has_official and faq_heading_has_hotel:
                    result['Title Format Correct'] = 'Yes'
                    result['Notes'] += ' - FAQ heading is compliant'
                    findings.append("*** FAQ heading is COMPLIANT ***")
                    print(f"  *** FAQ heading is COMPLIANT ***")
            
            result['Detailed_Findings'] = ' | '.join(findings)
            browser.close()
            
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
        result['Detailed_Findings'] = f"Error: {str(e)}"
    
    return result

def run_thorough_analysis(input_file, max_urls=50):
    """Run thorough FAQ analysis."""
    print(f"Running THOROUGH FAQ Analysis on {max_urls} Websites")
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
            
            result = thorough_faq_analysis(url, str(hotel_name) if pd.notna(hotel_name) else '')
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
                'Title Format Correct', 'Notes', 'Detailed_Findings'
            ]
            
            result_df = result_df[column_order]
            
            # Save to Excel
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"thorough_faq_analysis_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\thorough_faq_analysis_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"THOROUGH Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nTHOROUGH Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Run Thorough FAQ Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=50, help='Maximum number of URLs to process (default: 50)')
    
    args = parser.parse_args()
    
    run_thorough_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
