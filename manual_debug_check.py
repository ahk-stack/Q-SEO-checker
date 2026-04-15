import time
from playwright.sync_api import sync_playwright

def manual_debug_check(url, hotel_name):
    """Manual debug check to see what's actually on the page."""
    print(f"\n{'='*80}")
    print(f"MANUAL DEBUG CHECK: {hotel_name}")
    print(f"URL: {url}")
    print(f"{'='*80}")
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)  # Show browser
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            print(f"\n1. Loading page...")
            page.goto(url, timeout=60000)
            time.sleep(10)
            
            print(f"Page title: {page.title()}")
            
            # Get ALL text content
            print(f"\n2. Page content analysis:")
            page_text = page.text_content('body')
            print(f"Total page text length: {len(page_text)} characters")
            
            # Look for FAQ indicators in text
            faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'preguntas frecuentes', 'frequently asked questions', 'faqs', 'question', 'answer', 'respuesta', 'réponse', 'help', 'aide', 'support', 'ayuda', 'assistenza', 'hilfe', 'ajuda', 'dúvidas']
            
            found_indicators = []
            for indicator in faq_indicators:
                if indicator in page_text.lower():
                    found_indicators.append(indicator)
            
            print(f"FAQ indicators found: {found_indicators}")
            
            # Look for ALL headings
            print(f"\n3. ALL HEADINGS (H1-H6):")
            all_headings = page.evaluate("""() => {
                const headings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'));
                return headings.map(el => ({
                    text: el.textContent.trim(),
                    tagName: el.tagName.toUpperCase(),
                    id: el.id || '',
                    className: el.className || '',
                    isVisible: el.offsetWidth > 0 && el.offsetHeight > 0
                }));
            }""")
            
            for i, heading in enumerate(all_headings):
                print(f"  {i+1}. {heading['tagName']}: '{heading['text']}' (visible: {heading['isVisible']})")
                
                # Check if heading contains FAQ indicators
                heading_lower = heading['text'].lower()
                for indicator in faq_indicators:
                    if indicator in heading_lower:
                        print(f"      *** CONTAINS FAQ INDICATOR: {indicator} ***")
            
            # Look for ALL links
            print(f"\n4. ALL LINKS (first 20):")
            all_links = page.evaluate("""() => {
                const links = Array.from(document.querySelectorAll('a[href]'));
                return links.slice(0, 20).map(link => ({
                    href: link.href,
                    text: link.textContent.trim(),
                    title: link.getAttribute('title') || '',
                    className: link.getAttribute('class') || ''
                }));
            }""")
            
            for i, link in enumerate(all_links):
                print(f"  {i+1}. '{link['text']}' -> {link['href']}")
                
                # Check if link contains FAQ indicators
                link_text_lower = link['text'].lower()
                link_title_lower = link['title'].lower()
                link_class_lower = link['className'].lower()
                
                for indicator in faq_indicators:
                    if indicator in link_text_lower or indicator in link_title_lower or indicator in link_class_lower:
                        print(f"      *** CONTAINS FAQ INDICATOR: {indicator} ***")
            
            # Look for questions
            print(f"\n5. QUESTIONS (first 10):")
            questions = page.evaluate("""() => {
                const elements = Array.from(document.querySelectorAll('*'));
                const questions = elements.filter(el => {
                    const text = el.textContent.trim();
                    return text.includes('?') && el.offsetWidth > 0 && el.offsetHeight > 0;
                });
                return questions.slice(0, 10).map(el => ({
                    text: el.textContent.trim(),
                    tagName: el.tagName.toUpperCase(),
                    className: el.className || ''
                }));
            }""")
            
            for i, question in enumerate(questions):
                print(f"  {i+1}. {question['tagName']}: '{question['text']}'")
            
            # Check footer
            print(f"\n6. FOOTER ANALYSIS:")
            footer_selectors = ['footer', '.footer', '#footer']
            for selector in footer_selectors:
                try:
                    footer = page.locator(selector).first
                    if footer.count() > 0:
                        footer_text = footer.text_content()
                        print(f"  Footer found ({selector}): {footer_text[:200]}...")
                        
                        # Check if footer contains FAQ indicators
                        footer_lower = footer_text.lower()
                        for indicator in faq_indicators:
                            if indicator in footer_lower:
                                print(f"      *** FOOTER CONTAINS FAQ INDICATOR: {indicator} ***")
                        break
                except:
                    continue
            
            # Check for watermarks
            print(f"\n7. WATERMARK CHECK:")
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
            
            page_lower = page_text.lower()
            for watermark in watermark_texts:
                if watermark in page_lower:
                    print(f"  *** WATERMARK FOUND: {watermark} ***")
            
            input("\nPress Enter to continue to next site...")
            browser.close()
            
    except Exception as e:
        print(f"ERROR: {str(e)}")

def main():
    # Test specific problematic sites
    sites_to_check = [
        ("https://www.universalbeachhotels.com/en/hoteles/acapulco-loret-de-mar", "Acapulco Lloret De Mar"),
        ("https://baixa.bessahotel.com/es/es-home/", "BessaHotel Baixa Porto"),
        ("https://boavista.bessahotel.com/en/en-home/", "BessaHotel Boavista Porto"),
        ("https://liberdade.bessahotel.com/en/en-home/", "BessaHotel Liberdade Lisboa"),
        ("https://www.hotel-belle-juliette-paris.com/fr/", "Belle Juliette Hotel and Spa Paris"),
        ("https://hotel-bedford.com/2/", "Bedford Paris"),
        ("https://www.hotel-de-berny.com/", "Berny Antony")
    ]
    
    print("MANUAL DEBUG CHECK")
    print("=" * 80)
    
    for url, name in sites_to_check:
        manual_debug_check(url, name)

if __name__ == "__main__":
    main()
