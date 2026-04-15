import pandas as pd
import time
from datetime import datetime
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse, urljoin
import re

def highly_precise_analysis(url, hotel_name=''):
    """Highly precise FAQ analysis with maximum accuracy and proper timing."""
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
            
            # EXTENDED LOADING WITH PROPER TIMING
            page.goto(url, timeout=60000)  # 60 second timeout
            time.sleep(10)  # 10 seconds for initial load
            
            # Wait for network to be idle
            try:
                page.wait_for_load_state('networkidle', timeout=15000)
            except:
                pass
            
            # Additional wait for dynamic content
            time.sleep(8)
            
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
            
            # STEP 1: WATERMARK DETECTION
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
            
            # STEP 2: COMPREHENSIVE FAQ CONTENT ANALYSIS
            print(f"  --- Comprehensive FAQ content analysis ---")
            
            # Very detailed FAQ element detection
            faq_content_analysis = page.evaluate("""() => {
                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                
                // 1. FAQ HEADINGS (H1-H6) - VERY STRICT
                const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .filter(el => {
                        const text = el.textContent.trim();
                        const textLower = text.toLowerCase();
                        const hasFaqIndicator = faqIndicators.some(indicator => textLower.includes(indicator));
                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                        const isReasonableLength = text.length > 8 && text.length < 200;
                        const isNotCookieText = !textLower.includes('cookie') && !textLower.includes('consent') && !textLower.includes('privacy');
                        const isNotNavigation = !el.closest('nav') && !el.closest('.nav') && !el.closest('.navigation') && !el.closest('.menu') && !el.closest('header');
                        const isNotFooter = !el.closest('footer') && !el.closest('.footer');
                        return hasFaqIndicator && isVisible && isReasonableLength && isNotCookieText && isNotNavigation && isNotFooter;
                    })
                    .map(el => ({
                        text: el.textContent.trim(),
                        tagName: el.tagName.toUpperCase(),
                        id: el.id || '',
                        className: el.className || '',
                        level: parseInt(el.tagName.charAt(1)),
                        parentClass: el.parentElement ? el.parentElement.className : '',
                        parentId: el.parentElement ? el.parentElement.id : ''
                    }))
                    .sort((a, b) => a.level - b.level);
                
                // 2. FAQ SECTIONS - VERY STRICT
                const faqSections = Array.from(document.querySelectorAll('div, section, article, main, aside'))
                    .filter(el => {
                        const text = el.textContent.trim().toLowerCase();
                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                        const hasMultipleQuestions = (text.match(/\?/g) || []).length >= 5;
                        const hasSubstantialContent = el.textContent.length > 1000;
                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                        const isNotCookieSection = !text.includes('cookie') && !text.includes('consent') && !text.includes('privacy');
                        const isNotNavigation = !el.closest('nav') && !el.closest('.nav') && !el.closest('.navigation') && !el.closest('.menu') && !el.closest('header');
                        const isNotFooter = !el.closest('footer') && !el.closest('.footer');
                        return hasFaqIndicator && (hasMultipleQuestions || hasSubstantialContent) && isVisible && isNotCookieSection && isNotNavigation && isNotFooter;
                    })
                    .map(el => ({
                        text: el.textContent.trim().substring(0, 500),
                        tagName: el.tagName.toUpperCase(),
                        questionCount: (el.textContent.match(/\?/g) || []).length,
                        id: el.id || '',
                        className: el.className || '',
                        parentClass: el.parentElement ? el.parentElement.className : ''
                    }));
                
                // 3. QUESTION ELEMENTS - VERY STRICT
                const questionElements = Array.from(document.querySelectorAll('*'))
                    .filter(el => {
                        const text = el.textContent.trim();
                        const hasQuestion = text.includes('?');
                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                        const isReasonableLength = text.length > 20 && text.length < 500;
                        const isNotCookieText = !text.toLowerCase().includes('cookie') && !text.toLowerCase().includes('consent') && !text.toLowerCase().includes('privacy');
                        const isNotNavigation = !el.closest('nav') && !el.closest('.nav') && !el.closest('.navigation') && !el.closest('.menu') && !el.closest('header');
                        const isNotFooter = !el.closest('footer') && !el.closest('.footer');
                        const isNotButton = !el.closest('button') && !el.closest('.button') && !el.closest('input');
                        return hasQuestion && isVisible && isReasonableLength && isNotCookieText && isNotNavigation && isNotFooter && isNotButton;
                    })
                    .map(el => ({
                        text: el.textContent.trim(),
                        tagName: el.tagName.toUpperCase(),
                        className: el.className || '',
                        parentClass: el.parentElement ? el.parentElement.className : ''
                    }));
                
                // 4. FAQ LINKS - VERY STRICT
                const faqLinks = Array.from(document.querySelectorAll('a[href]'))
                    .filter(link => {
                        const text = link.textContent.trim().toLowerCase();
                        const title = (link.getAttribute('title') || '').toLowerCase();
                        const className = (link.getAttribute('class') || '').toLowerCase();
                        const id = (link.getAttribute('id') || '').toLowerCase();
                        const parentText = link.parentElement ? link.parentElement.textContent.trim().toLowerCase() : '';
                        const combinedText = text + ' ' + title + ' ' + className + ' ' + id + ' ' + parentText;
                        return faqIndicators.some(indicator => combinedText.includes(indicator));
                    })
                    .map(link => ({
                        href: link.href,
                        text: link.textContent.trim(),
                        title: link.getAttribute('title') || '',
                        className: link.getAttribute('class') || '',
                        id: link.getAttribute('id') || '',
                        parentClass: link.parentElement ? link.parentElement.className : ''
                    }));
                
                return {
                    faqHeadings,
                    faqSections,
                    questionElements,
                    faqLinks
                };
            }""")
            
            findings.append(f"Comprehensive FAQ analysis:")
            findings.append(f"  - FAQ Headings: {len(faq_content_analysis['faqHeadings'])}")
            findings.append(f"  - FAQ Sections: {len(faq_content_analysis['faqSections'])}")
            findings.append(f"  - Question Elements: {len(faq_content_analysis['questionElements'])}")
            findings.append(f"  - FAQ Links: {len(faq_content_analysis['faqLinks'])}")
            
            # Log detailed FAQ headings
            for i, heading in enumerate(faq_content_analysis['faqHeadings'][:5]):
                findings.append(f"    FAQ Heading {i+1}: {heading['tagName']} - {heading['text']}")
            
            # STEP 3: VERY STRICT HOMEPAGE FAQ DETERMINATION
            print(f"  --- Very strict homepage FAQ determination ---")
            
            # EXTREMELY STRICT criteria for FAQ on main page
            homepage_has_major_faq = False
            homepage_faq_reason = ""
            
            # Check for clear FAQ headings
            if faq_content_analysis['faqHeadings']:
                clear_faq_headings = [h for h in faq_content_analysis['faqHeadings'] 
                                      if any(indicator in h['text'].lower() for indicator in faq_indicators)]
                if clear_faq_headings:
                    homepage_has_major_faq = True
                    homepage_faq_reason = f"Clear FAQ heading found: {clear_faq_headings[0]['text']}"
            
            # Check for substantial FAQ sections
            elif faq_content_analysis['faqSections']:
                if faq_content_analysis['faqSections'][0]['questionCount'] >= 8:
                    homepage_has_major_faq = True
                    homepage_faq_reason = f"FAQ section with {faq_content_analysis['faqSections'][0]['questionCount']} questions"
            
            # Check for many question elements
            elif len(faq_content_analysis['questionElements']) >= 12:
                homepage_has_major_faq = True
                homepage_faq_reason = f"{len(faq_content_analysis['questionElements'])} question elements found"
            
            if homepage_has_major_faq:
                print(f"  *** MAJOR FAQ CONFIRMED ON HOMEPAGE ***")
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = f"Major FAQ confirmed on homepage: {homepage_faq_reason}"
                
                # Get best FAQ title with strict criteria
                best_faq_title = None
                best_faq_tag = 'Not Found'
                
                if faq_content_analysis['faqHeadings']:
                    # Only use headings that are clearly FAQ-related
                    clear_faq_headings = [h for h in faq_content_analysis['faqHeadings'] 
                                          if any(indicator in h['text'].lower() for indicator in faq_indicators)]
                    if clear_faq_headings:
                        best_faq_title = clear_faq_headings[0]['text']
                        best_faq_tag = clear_faq_headings[0]['tagName']
                        findings.append(f"Best FAQ heading: {best_faq_tag} - {best_faq_title}")
                
                if best_faq_title and len(best_faq_title.strip()) > 8:
                    result['FAQ Title H1 Tag'] = best_faq_tag
                    result['FAQ Title Text'] = best_faq_title
                
                if faq_content_analysis['questionElements']:
                    result['FAQ Questions H2 Tag'] = faq_content_analysis['questionElements'][0]['tagName']
                
            else:
                # STEP 4: THOROUGH DEDICATED FAQ PAGE SEARCH
                print(f"  --- Thorough dedicated FAQ page search ---")
                
                verified_dedicated_faq_pages = []
                
                # Test FAQ links with thorough analysis
                for link in faq_content_analysis['faqLinks'][:12]:  # Test first 12 links
                    href = link['href']
                    text = link['text']
                    
                    try:
                        print(f"    Testing FAQ link: {href}")
                        response = page.request.get(href, timeout=20000)  # 20 second timeout
                        if response.status == 200:
                            current_url = page.url
                            page.goto(href, timeout=25000)  # 25 second timeout
                            time.sleep(10)  # 10 seconds for page load
                            
                            # Wait for network to be idle
                            try:
                                page.wait_for_load_state('networkidle', timeout=15000)
                            except:
                                pass
                            
                            # Additional wait for dynamic content
                            time.sleep(8)
                            
                            # Thorough analysis of linked page
                            linked_page_analysis = page.evaluate("""() => {
                                const faqIndicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas'];
                                
                                const pageTitle = document.title.toLowerCase();
                                const pageUrl = window.location.href.toLowerCase();
                                const pageText = document.body.textContent.toLowerCase();
                                
                                const hasFaqInTitle = faqIndicators.some(indicator => pageTitle.includes(indicator));
                                const hasFaqInUrl = faqIndicators.some(indicator => pageUrl.includes(indicator));
                                const hasFaqInText = faqIndicators.some(indicator => pageText.includes(indicator));
                                
                                // FAQ HEADINGS on linked page - VERY STRICT
                                const faqHeadings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                        const isReasonableLength = text.length > 8 && text.length < 200;
                                        const isNotCookieText = !text.includes('cookie') && !text.includes('consent') && !text.includes('privacy');
                                        const isNotNavigation = !el.closest('nav') && !el.closest('.nav') && !el.closest('.navigation') && !el.closest('.menu') && !el.closest('header');
                                        const isNotFooter = !el.closest('footer') && !el.closest('.footer');
                                        return hasFaqIndicator && isVisible && isReasonableLength && isNotCookieText && isNotNavigation && isNotFooter;
                                    })
                                    .map(el => ({
                                        text: el.textContent.trim(),
                                        tagName: el.tagName.toUpperCase(),
                                        level: parseInt(el.tagName.charAt(1))
                                    }))
                                    .sort((a, b) => a.level - b.level);
                                
                                // FAQ SECTIONS on linked page - VERY STRICT
                                const faqSections = Array.from(document.querySelectorAll('div, section, article'))
                                    .filter(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        const hasFaqIndicator = faqIndicators.some(indicator => text.includes(indicator));
                                        const hasMultipleQuestions = (text.match(/\?/g) || []).length >= 5;
                                        const hasSubstantialContent = el.textContent.length > 1000;
                                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                        const isNotCookieSection = !text.includes('cookie') && !text.includes('consent') && !text.includes('privacy');
                                        const isNotNavigation = !el.closest('nav') && !el.closest('.nav') && !el.closest('.navigation') && !el.closest('.menu') && !el.closest('header');
                                        const isNotFooter = !el.closest('footer') && !el.closest('.footer');
                                        return hasFaqIndicator && (hasMultipleQuestions || hasSubstantialContent) && isVisible && isNotCookieSection && isNotNavigation && isNotFooter;
                                    });
                                
                                // QUESTIONS on linked page - VERY STRICT
                                const questions = Array.from(document.querySelectorAll('*'))
                                    .filter(el => {
                                        const text = el.textContent.trim();
                                        const hasQuestion = text.includes('?');
                                        const isVisible = el.offsetWidth > 0 && el.offsetHeight > 0;
                                        const isReasonableLength = text.length > 20 && text.length < 500;
                                        const isNotCookieText = !text.toLowerCase().includes('cookie') && !text.toLowerCase().includes('consent') && !text.toLowerCase().includes('privacy');
                                        const isNotNavigation = !el.closest('nav') && !el.closest('.nav') && !el.closest('.navigation') && !el.closest('.menu') && !el.closest('header');
                                        const isNotFooter = !el.closest('footer') && !el.closest('.footer');
                                        const isNotButton = !el.closest('button') && !el.closest('.button') && !el.closest('input');
                                        return hasQuestion && isVisible && isReasonableLength && isNotCookieText && isNotNavigation && isNotFooter && isNotButton;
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
                            
                            # VERY STRICT criteria for dedicated FAQ page
                            is_dedicated_faq = (
                                linked_page_analysis['hasFaqInTitle'] or
                                (linked_page_analysis['hasFaqInUrl'] and 
                                 (len(linked_page_analysis['faqHeadings']) > 0 or linked_page_analysis['faqSections'] > 0)) or
                                (linked_page_analysis['hasFaqInText'] and 
                                 (len(linked_page_analysis['faqHeadings']) > 0 or linked_page_analysis['faqSections'] > 0))
                            )
                            
                            if is_dedicated_faq:
                                verified_dedicated_faq_pages.append({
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
                if not verified_dedicated_faq_pages:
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
                            response = page.request.get(test_url, timeout=15000)
                            if response.status == 200:
                                print(f"    Found accessible: {test_url}")
                                
                                page.goto(test_url, timeout=20000)
                                time.sleep(10)
                                
                                # Wait for network to be idle
                                try:
                                    page.wait_for_load_state('networkidle', timeout=10000)
                                except:
                                    pass
                                
                                # Additional wait for dynamic content
                                time.sleep(5)
                                
                                quick_text = page.text_content('body').lower()
                                quick_has_faq = any(indicator in quick_text for indicator in faq_indicators)
                                
                                if quick_has_faq:
                                    verified_dedicated_faq_pages.append({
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
                
                # STEP 6: SELECT BEST DEDICATED FAQ PAGE
                if verified_dedicated_faq_pages:
                    # Score each FAQ page
                    for page_info in verified_dedicated_faq_pages:
                        score = 0
                        if page_info['hasFaqInTitle']: score += 15
                        if page_info['hasFaqInUrl']: score += 10
                        score += page_info['sections'] * 4
                        score += min(page_info['questions'], 20)
                        if page_info['faqHeadings']: score += 8
                        page_info['score'] = score
                    
                    # Select best page
                    best_page = max(verified_dedicated_faq_pages, key=lambda x: x['score'])
                    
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
                    result['Notes'] = 'No FAQ content found on homepage or dedicated pages'
            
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

def run_highly_precise_analysis(input_file, max_urls=30):
    """Run highly precise FAQ analysis."""
    print(f"Running HIGHLY PRECISE FAQ Analysis on {max_urls} Websites")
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
            
            result = highly_precise_analysis(url, str(hotel_name) if pd.notna(hotel_name) else '')
            results.append(result)
            
            # Print summary
            print(f"\n  Summary:")
            print(f"  - FAQ Page URL: {result['FAQ Page URL'] or 'Not found'}")
            print(f"  - FAQ Location: {result['FAQ Location']}")
            print(f"  - FAQ Title: {result['FAQ Title Text']}")
            print(f"  - Watermark: {result['Watermark Status']}")
            print(f"  - Title Format Correct: {result['Title Format Correct']}")
            print(f"  - Notes: {result['Notes']}")
            
            # Longer pause between sites
            time.sleep(5)
        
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
            output_file = f"highly_precise_analysis_{timestamp}.xlsx"
            
            result_df.to_excel(output_file, index=False)
            
            # Copy to Downloads
            import shutil
            downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\highly_precise_analysis_{timestamp}.xlsx"
            shutil.copy(output_file, downloads_file)
            
            print("\n" + "=" * 80)
            print(f"HIGHLY PRECISE Analysis Complete! Results saved to: {output_file}")
            print(f"Also copied to Downloads: {downloads_file}")
            
            # Print summary statistics
            print("\nHIGHLY PRECISE Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Run Highly Precise FAQ Analysis')
    parser.add_argument('--input', default='corrections_sheet.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--max-urls', type=int, default=30, help='Maximum number of URLs to process (default: 30)')
    
    args = parser.parse_args()
    
    run_highly_precise_analysis(
        input_file=args.input,
        max_urls=args.max_urls
    )
