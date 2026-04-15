import time
from playwright.sync_api import sync_playwright

def debug_hotel(url, hotel_name):
    """Debug specific hotel websites to find correct FAQ pages."""
    print(f"\n{'='*60}")
    print(f"DEBUGGING: {hotel_name}")
    print(f"URL: {url}")
    print(f"{'='*60}")
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)  # Show browser for debugging
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            print(f"\n1. Loading main page...")
            page.goto(url, timeout=30000)
            time.sleep(5)
            
            print(f"Page title: {page.title()}")
            
            # Check for FAQ indicators on main page
            page_text = page.text_content('body').lower()
            faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas']
            
            main_page_has_faq = any(indicator in page_text for indicator in faq_indicators)
            print(f"Main page has FAQ indicators: {main_page_has_faq}")
            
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
                    className: el.className || '',
                    id: el.id || '',
                    isHeading: el.tagName.match(/^H[1-6]$/)
                })).sort((a, b) => {
                    if (a.isHeading && !b.isHeading) return -1;
                    if (!a.isHeading && b.isHeading) return 1;
                    return 0;
                });
            }""")
            
            print(f"\n2. FAQ elements on main page ({len(faq_elements)} found):")
            for i, elem in enumerate(faq_elements[:10]):
                elem_type = "HEADING" if elem['isHeading'] else "ELEMENT"
                print(f"   {i+1}. {elem_type} {elem['tagName']}: {elem['text']}")
            
            # Look for FAQ links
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
                    const combinedText = (link.text + ' ' + link.title + ' ' + link.className + ' ' + link.id + ' ' + link.parentText).toLowerCase();
                    return faqIndicators.some(indicator => combinedText.includes(indicator));
                });
            }""")
            
            print(f"\n3. FAQ links found ({len(faq_links)}):")
            for i, link in enumerate(faq_links[:15]):
                print(f"   {i+1}. '{link['text']}' -> {link['href']}")
            
            # Test each FAQ link
            print(f"\n4. Testing FAQ links...")
            verified_faq_pages = []
            
            for i, link in enumerate(faq_links[:10]):  # Test first 10 links
                href = link['href']
                text = link['text']
                
                try:
                    print(f"\n   Testing link {i+1}: {href}")
                    response = page.request.get(href, timeout=10000)
                    if response.status == 200:
                        print(f"      ✓ Accessible (status {response.status})")
                        
                        # Navigate to check content
                        current_url = page.url
                        page.goto(href, timeout=15000)
                        time.sleep(3)
                        
                        # Check if this is really a FAQ page
                        faq_page_text = page.text_content('body').lower()
                        page_has_faq_content = any(indicator in faq_page_text for indicator in faq_indicators)
                        
                        # Look for questions on this page
                        page_questions = page.evaluate("""() => {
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
                        
                        # Look for FAQ headings
                        page_faq_headings = page.evaluate("""() => {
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
                        
                        print(f"      - Has FAQ content: {page_has_faq_content}")
                        print(f"      - Questions found: {page_questions}")
                        print(f"      - FAQ elements: {len(page_faq_headings)}")
                        
                        if page_faq_headings:
                            print(f"      - First FAQ element: {page_faq_headings[0]['tagName']}: {page_faq_headings[0]['text']}")
                        
                        # Check if this is a real FAQ page
                        is_real_faq_page = page_has_faq_content or page_questions > 0 or len(page_faq_headings) > 0
                        
                        if is_real_faq_page:
                            verified_faq_pages.append({
                                'url': href,
                                'text': text,
                                'title': page.title(),
                                'has_content': page_has_faq_content,
                                'questions': page_questions,
                                'elements': len(page_faq_headings),
                                'first_element': page_faq_headings[0] if page_faq_headings else None
                            })
                            print(f"      *** CONFIRMED: REAL FAQ PAGE ***")
                        else:
                            print(f"      - Not a real FAQ page")
                        
                        page.goto(current_url)  # Go back
                    else:
                        print(f"      ✗ Not accessible (status {response.status})")
                        
                except Exception as e:
                    print(f"      ✗ Error: {str(e)}")
                    continue
            
            # Summary of verified FAQ pages
            print(f"\n5. VERIFIED FAQ PAGES ({len(verified_faq_pages)}):")
            for i, faq_page in enumerate(verified_faq_pages):
                print(f"   {i+1}. {faq_page['url']}")
                print(f"      Text: '{faq_page['text']}'")
                print(f"      Title: {faq_page['title']}")
                print(f"      Content: {faq_page['has_content']}, Questions: {faq_page['questions']}, Elements: {faq_page['elements']}")
                if faq_page['first_element']:
                    print(f"      First element: {faq_page['first_element']['tagName']}: {faq_page['first_element']['text']}")
                print()
            
            # Check for common FAQ URL patterns
            print(f"6. TESTING COMMON FAQ URL PATTERNS...")
            from urllib.parse import urlparse, urljoin
            
            base_url = urlparse(url).scheme + "://" + urlparse(url).netloc
            common_faq_patterns = [
                '/faq',
                '/faqs',
                '/faq/',
                '/faqs/',
                '/preguntas-frecuentes',
                '/preguntas',
                '/questions',
                '/help',
                '/support',
                '/aide',
                '/hilfe',
                '/ajuda'
            ]
            
            for pattern in common_faq_patterns:
                test_url = urljoin(base_url, pattern)
                try:
                    response = page.request.get(test_url, timeout=8000)
                    if response.status == 200:
                        print(f"   ✓ Found: {test_url}")
                        
                        # Quick check if it's a FAQ page
                        page.goto(test_url, timeout=10000)
                        time.sleep(2)
                        quick_text = page.text_content('body').lower()
                        quick_has_faq = any(indicator in quick_text for indicator in faq_indicators)
                        
                        if quick_has_faq:
                            print(f"      *** POTENTIAL FAQ PAGE ***")
                            verified_faq_pages.append({
                                'url': test_url,
                                'text': f"Direct URL pattern: {pattern}",
                                'title': page.title(),
                                'has_content': quick_has_faq,
                                'questions': 0,
                                'elements': 0,
                                'first_element': None
                            })
                        
                        page.goto(url)  # Go back
                except:
                    continue
            
            # Final recommendation
            print(f"\n7. RECOMMENDATION:")
            if verified_faq_pages:
                best_page = max(verified_faq_pages, key=lambda x: (x['elements'] + x['questions']))
                print(f"   BEST FAQ PAGE: {best_page['url']}")
                print(f"   Reason: {best_page['elements']} elements + {best_page['questions']} questions")
                if best_page['first_element']:
                    print(f"   Title: {best_page['first_element']['text']}")
            else:
                print(f"   NO FAQ PAGE FOUND")
            
            input("\nPress Enter to continue to next hotel...")
            browser.close()
            
    except Exception as e:
        print(f"ERROR: {str(e)}")

def main():
    # Hotels to debug
    hotels_to_debug = [
        ("https://www.universalbeachhotels.com/en/hoteles/acapulco-loret-de-mar", "Acapulco Lloret De Mar"),
        ("https://baixa.bessahotel.com/es/es-home/", "BessaHotel Baixa Porto"),
        ("https://boavista.bessahotel.com/en/en-home/", "BessaHotel Boavista Porto"),
        ("https://liberdade.bessahotel.com/en/en-home/", "BessaHotel Liberdade Lisboa")
    ]
    
    print("DEBUGGING SPECIFIC HOTELS")
    print("=" * 80)
    
    for url, name in hotels_to_debug:
        debug_hotel(url, name)
    
    print("\n" + "=" * 80)
    print("DEBUGGING COMPLETE")

if __name__ == "__main__":
    main()
