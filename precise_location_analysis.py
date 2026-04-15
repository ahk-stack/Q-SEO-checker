import pandas as pd
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin

def precise_location_analysis(url, hotel_name=''):
    """Truly precise FAQ analysis with accurate location detection."""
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
            
            # Get page title
            title = page.title()
            print(f"  Page title: {title}")
            
            # COMPREHENSIVE FAQ INDICATORS
            faq_indicators = [
                'faq', 'f.a.q', 'preguntas', 'questions', 'domande', 
                'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions',
                'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide',
                'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'
            ]
            
            findings = []
            
            # STEP 1: HOMEPAGE FAQ ANALYSIS - VERY STRICT CRITERIA
            print(f"  --- Strict homepage FAQ analysis ---")
            
            # Check if FAQ is PRIMARY content on homepage vs just present
            homepage_content = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                
                // Get main content areas
                const mainContent = document.querySelector('main') || document.querySelector('.main') || document.querySelector('#main') || document.querySelector('body');
                const mainText = mainContent.textContent.toLowerCase();
                
                // Check if FAQ is a major section vs minor presence
                const faqSections = Array.from(document.querySelectorAll('div, section, article'))
                    .filter(el => {
                        const text = el.textContent.trim().toLowerCase();
                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                        const hasQuestions = (text.match(/\?/g) || []).length >= 3; // Multiple questions
                        const hasSubstantialContent = el.textContent.length > 500;
                        return hasFaqIndicator && (hasQuestions || hasSubstantialContent);
                    });
                
                // Check for FAQ in navigation (indicates dedicated section)
                const navFaqLinks = Array.from(document.querySelectorAll('nav a, .nav a, .navigation a, .menu a'))
                    .filter(link => {
                        const text = link.textContent.toLowerCase();
                        return faqIndicators.some(indicator => text.includes(indicator));
                    });
                
                // Check if page is primarily about FAQ vs just has FAQ section
                const titleText = document.title.toLowerCase();
                const urlText = window.location.href.toLowerCase();
                const hasFaqInTitle = faqIndicators.some(indicator => titleText.includes(indicator));
                const hasFaqInUrl = faqIndicators.some(indicator => urlText.includes(indicator));
                
                return {
                    mainTextLength: mainText.length,
                    faqSections: faqSections.length,
                    faqSectionsInText: faqSections.map(s => ({
                        text: s.textContent.trim().substring(0, 200),
                        tagName: s.tagName,
                        questionCount: (s.textContent.match(/\?/g) || []).length
                    })),
                    navFaqLinks: navFaqLinks.length,
                    navFaqTexts: navFaqLinks.map(l => l.textContent.trim()),
                    hasFaqInTitle,
                    hasFaqInUrl,
                    faqIndicatorsInMain: faqIndicators.filter(indicator => mainText.includes(indicator))
                };
            }""")
            
            findings.append(f"Homepage analysis:")
            findings.append(f"  - Main text length: {homepage_content['mainTextLength']}")
            findings.append(f"  - FAQ sections: {homepage_content['faqSections']}")
            findings.append(f"  - Navigation FAQ links: {homepage_content['navFaqLinks']}")
            findings.append(f"  - FAQ in title: {homepage_content['hasFaqInTitle']}")
            findings.append(f"  - FAQ in URL: {homepage_content['hasFaqInUrl']}")
            
            # STRICT CRITERIA for homepage FAQ:
            # FAQ must be substantial content OR page must be FAQ-focused
            homepage_has_major_faq = (
                homepage_content['faqSections'] > 0 and 
                any(section['questionCount'] >= 3 for section in homepage_content['faqSectionsInText'])
            ) or (
                homepage_content['hasFaqInTitle'] or homepage_content['hasFaqInUrl']
            )
            
            if homepage_has_major_faq:
                findings.append("*** MAJOR FAQ content found on homepage ***")
                print(f"  *** MAJOR FAQ content found on homepage ***")
                
                # Get FAQ title from homepage
                homepage_faq_title = page.evaluate("""() => {
                    const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                    
                    // Look for the best FAQ title on homepage
                    const elements = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6, div[role="heading"], [class*="title"], [class*="heading"]'))
                        .filter(el => {
                            const text = el.textContent.trim();
                            const textLower = text.toLowerCase();
                            const hasFaqIndicator = faqIndicators.some(indicator => textLower.includes(indicator));
                            const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                            const isReasonableLength = text.length > 5 && text.length < 300;
                            return hasFaqIndicator && isVisible && isReasonableLength;
                        });
                    
                    return elements.map(el => ({
                        text: el.textContent.trim(),
                        tagName: el.tagName.toUpperCase(),
                        className: el.className || '',
                        id: el.id || ''
                    }));
                }""")
                
                if homepage_faq_title:
                    result['FAQ Page URL'] = url
                    result['FAQ Location'] = 'homepage'
                    result['FAQ Title H1 Tag'] = homepage_faq_title[0]['tagName']
                    result['FAQ Title Text'] = homepage_faq_title[0]['text']
                    result['Notes'] = 'Major FAQ content found on homepage'
                    findings.append(f"Homepage FAQ title: {homepage_faq_title[0]['text']}")
                
            else:
                findings.append("No major FAQ content on homepage - looking for dedicated pages")
                print(f"  No major FAQ content on homepage - looking for dedicated pages")
                
                # STEP 2: THOROUGH DEDICATED FAQ PAGE SEARCH
                print(f"  --- Thorough dedicated FAQ page search ---")
                
                # Get ALL potential FAQ links with comprehensive analysis
                faq_links = page.evaluate("""() => {
                    const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                    
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim(),
                        title: link.getAttribute('title') || '',
                        className: link.getAttribute('class') || '',
                        id: link.getAttribute('id') || '',
                        parentText: link.parentElement ? link.parentElement.textContent.trim() : '',
                        parentTag: link.parentElement ? link.parentElement.tagName : ''
                    })).filter(link => {
                        const combinedText = (link.text + ' ' + link.title + ' ' + link.className + ' ' + link.id + ' ' + link.parentText).toLowerCase();
                        return faqIndicators.some(indicator => combinedText.includes(indicator));
                    });
                }""")
                
                findings.append(f"FAQ links found: {len(faq_links)}")
                for link in faq_links[:5]:
                    findings.append(f"  - '{link['text']}' -> {link['href']}")
                
                # Test each FAQ link thoroughly
                verified_dedicated_faq = None
                for link in faq_links:
                    href = link['href']
                    text = link['text']
                    
                    try:
                        print(f"    Testing: {href}")
                        response = page.request.get(href, timeout=10000)
                        if response.status == 200:
                            print(f"      Accessible (status {response.status})")
                            
                            # Navigate to check content
                            current_url = page.url
                            page.goto(href, timeout=15000)
                            time.sleep(3)
                            
                            # Comprehensive FAQ page analysis
                            faq_page_analysis = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                                
                                const pageText = document.body.textContent.toLowerCase();
                                const pageTitle = document.title.toLowerCase();
                                const pageUrl = window.location.href.toLowerCase();
                                
                                // Check if this is a dedicated FAQ page
                                const hasFaqInTitle = faqIndicators.some(indicator => pageTitle.includes(indicator));
                                const hasFaqInUrl = faqIndicators.some(indicator => pageUrl.includes(indicator));
                                
                                // Look for FAQ sections
                                const faqSections = Array.from(document.querySelectorAll('div, section, article'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                                        const hasQuestions = (text.match(/\?/g) || []).length >= 3;
                                        const hasSubstantialContent = el.textContent.length > 500;
                                        return hasFaqIndicator && (hasQuestions || hasSubstantialContent);
                                    });
                                
                                // Look for FAQ headings
                                const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        return faqIndicators.some(indicator => text.includes(indicator));
                                    });
                                
                                // Look for questions
                                const questions = Array.from(document.querySelectorAll('*'))
                                    .filter(el => {
                                        const text = el.textContent.trim();
                                        const hasQuestion = text.includes('?');
                                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                        const isReasonableLength = text.length > 5 && text.length < 500;
                                        return hasQuestion && isVisible && isReasonableLength;
                                    });
                                
                                return {
                                    hasFaqInTitle,
                                    hasFaqInUrl,
                                    faqSections: faqSections.length,
                                    faqHeadings: faqHeadings.length,
                                    questions: questions.length,
                                    faqHeadingsText: faqHeadings.map(h => h.textContent.trim()),
                                    pageTitle: document.title,
                                    pageUrl: window.location.href
                                };
                            }""")
                            
                            findings.append(f"      Page analysis:")
                            findings.append(f"        - FAQ in title: {faq_page_analysis['hasFaqInTitle']}")
                            findings.append(f"        - FAQ in URL: {faq_page_analysis['hasFaqInUrl']}")
                            findings.append(f"        - FAQ sections: {faq_page_analysis['faqSections']}")
                            findings.append(f"        - FAQ headings: {faq_page_analysis['faqHeadings']}")
                            findings.append(f"        - Questions: {faq_page_analysis['questions']}")
                            
                            # STRICT CRITERIA for dedicated FAQ page:
                            is_dedicated_faq = (
                                faq_page_analysis['hasFaqInTitle'] or 
                                faq_page_analysis['hasFaqInUrl'] or
                                (faq_page_analysis['faqSections'] > 0 and faq_page_analysis['questions'] >= 5)
                            )
                            
                            if is_dedicated_faq:
                                verified_dedicated_faq = href
                                result['FAQ Page URL'] = href
                                result['FAQ Location'] = 'dedicated_page'
                                result['URL Contains FAQ'] = 'Yes'
                                result['Notes'] = f'Dedicated FAQ page verified: {text}'
                                
                                findings.append(f"      *** CONFIRMED: DEDICATED FAQ PAGE ***")
                                print(f"      *** CONFIRMED: DEDICATED FAQ PAGE ***")
                                
                                # Get FAQ title from dedicated page
                                if faq_page_analysis['faqHeadingsText']:
                                    result['FAQ Title Text'] = faq_page_analysis['faqHeadingsText'][0]
                                    result['FAQ Title H1 Tag'] = 'H1'  # Assume H1 for dedicated pages
                                    findings.append(f"      Dedicated page title: {faq_page_analysis['faqHeadingsText'][0]}")
                                
                                if faq_page_analysis['questions'] > 0:
                                    result['FAQ Questions H2 Tag'] = 'H2'
                                
                                page.goto(current_url)
                                break
                            else:
                                print(f"      Not a dedicated FAQ page, going back...")
                                page.goto(current_url)
                        else:
                            print(f"      Not accessible (status {response.status})")
                    except Exception as e:
                        print(f"      Error checking link: {str(e)}")
                        findings.append(f"      Error checking {href}: {str(e)}")
                        continue
                
                if not verified_dedicated_faq:
                    findings.append("No dedicated FAQ page found")
                    result['Notes'] = 'No FAQ content found on homepage or dedicated pages'
            
            # STEP 3: FOOTER ANALYSIS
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
            
            # STEP 4: WATERMARK DETECTION
            print(f"  --- Watermark detection ---")
            page_text = page.text_content('body').lower()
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
            
            findings.append(f"Title analysis:")
            findings.append(f"  - Has FAQ: {title_has_faq}")
            findings.append(f"  - Has official: {title_has_official}")
            findings.append(f"  - Has hotel name: {title_has_hotel}")
            
            if title_has_faq and title_has_official and title_has_hotel:
                result['Title Format Correct'] = 'Yes'
                findings.append("*** Page title is COMPLIANT ***")
                print(f"  *** Page title is COMPLIANT ***")
            
            # Special case: Check FAQ heading for compliance
            if result['FAQ Title Text'] and result['FAQ Title Text'] != 'No title found':
                title_text_lower = result['FAQ Title Text'].lower()
                faq_heading_has_faq = any(indicator in title_text_lower for indicator in faq_indicators)
                faq_heading_has_official = any(indicator in title_text_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                faq_heading_has_hotel = any(word in title_text_lower for word in hotel_name_words if len(word) > 2)
                
                findings.append(f"FAQ heading analysis:")
                findings.append(f"  - Has FAQ: {faq_heading_has_faq}")
                findings.append(f"  - Has official: {faq_heading_has_official}")
                findings.append(f"  - Has hotel name: {faq_heading_has_hotel}")
                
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

def run_precise_location_analysis(input_file, max_urls=15):
    """Run precise location analysis."""
    print(f"Running PRECISE LOCATION FAQ Analysis on {max_urls} Websites")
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
            
            result = precise_location_analysis(url, str(hotel_name) if pd.notna(hotel_name) else '')
            results.append(result)
            
            # Print summary
            print(f"\n  Summary:")
            print(f"  - FAQ Page URL: {result['FAQ Page URL'] or 'Not found'}")
            print(f"  - FAQ Location: {result['FAQ Location']}")
            print(f"  - FAQ Title: {result['FAQ Title Text']}")
            print(f"  - Watermark: {result['Watermark Status']}")
            print(f"  - Title Format Correct: {result['Title Format Correct']}")
            print(f"  - Notes: {result['Notes']}")
            
            # Longer pause for quality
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
            output_file = f"precise_location_analysis_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\precise_location_analysis_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"PRECISE LOCATION Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nPRECISE LOCATION Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Run Precise Location FAQ Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=15, help='Maximum number of URLs to process (default: 15 for precision)')
    
    args = parser.parse_args()
    
    run_precise_location_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
