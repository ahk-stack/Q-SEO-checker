from playwright.sync_api import sync_playwright
import time

def check_title_compliance():
    """Check title compliance for Belle Juliette and Bassano Paris."""
    
    sites_to_check = [
        ("https://www.hotel-belle-juliette-paris.com/fr/", "Belle Juliette Hotel and Spa Paris"),
        ("https://www.hotel-bassano.com/fr/", "Bassano Paris")
    ]
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = context.new_page()
        
        for url, hotel_name in sites_to_check:
            print(f"\nChecking: {hotel_name}")
            print(f"URL: {url}")
            print("-" * 50)
            
            try:
                page.goto(url, timeout=45000)  # Increased timeout
                time.sleep(3)
                
                # Get page title
                title = page.title()
                print(f"Page Title: {title}")
                
                # Get page content
                page_text = page.text_content('body').lower()
                
                # Look for FAQ headings
                headings = page.evaluate("""() => {
                    const headings = [];
                    for (let level = 1; level <= 6; level++) {
                        const elements = Array.from(document.querySelectorAll(`h${level}`));
                        elements.forEach(el => {
                            headings.push({
                                level: level,
                                text: el.textContent.trim(),
                                tagName: el.tagName.toUpperCase()
                            });
                        });
                    }
                    return headings;
                }""")
                
                print(f"\nFAQ-related headings found:")
                faq_headings = []
                for h in headings:
                    text_lower = h['text'].lower()
                    if any(term in text_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                        faq_headings.append(h)
                        print(f"  {h['tagName']}: {h['text']}")
                
                # Check title compliance
                title_lower = title.lower()
                hotel_name_lower = hotel_name.lower()
                
                # Check for FAQ indicators
                faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']
                title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
                
                # Check for official indicators
                official_indicators = ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell']
                title_has_official = any(indicator in title_lower for indicator in official_indicators)
                
                # Check for hotel name
                title_has_hotel = any(word in title_lower for word in hotel_name_lower.split() if len(word) > 2)
                
                print(f"\nTitle Compliance Check:")
                print(f"  Has FAQ indicator: {title_has_faq}")
                print(f"  Has official indicator: {title_has_official}")
                print(f"  Has hotel name: {title_has_hotel}")
                
                # Check FAQ headings for compliance
                if faq_headings:
                    for faq_heading in faq_headings:
                        heading_text = faq_heading['text'].lower()
                        heading_has_faq = any(indicator in heading_text for indicator in faq_indicators)
                        heading_has_official = any(indicator in heading_text for indicator in official_indicators)
                        heading_has_hotel = any(word in heading_text for word in hotel_name_lower.split() if len(word) > 2)
                        
                        print(f"\nFAQ Heading: {faq_heading['text']}")
                        print(f"  Has FAQ indicator: {heading_has_faq}")
                        print(f"  Has official indicator: {heading_has_official}")
                        print(f"  Has hotel name: {heading_has_hotel}")
                        
                        if heading_has_faq and heading_has_official and heading_has_hotel:
                            print(f"  *** COMPLIANT ***")
                        else:
                            print(f"  Not compliant")
                
                # Check for watermark
                watermark_texts = [
                    "Dynamic FAQ for hotels powered by Quicktext",
                    "FAQ dynamique pour hôtels générée par Quicktext",
                    "Preguntas frecuentes dinámicas para hoteles desarrolladas por Quicktext"
                ]
                
                watermark_found = False
                for watermark in watermark_texts:
                    if watermark.lower() in page_text:
                        print(f"\nWatermark found: {watermark}")
                        watermark_found = True
                        break
                
                if not watermark_found:
                    print(f"\nNo watermark found")
                
            except Exception as e:
                print(f"ERROR: {str(e)}")
        
        browser.close()

if __name__ == "__main__":
    check_title_compliance()
