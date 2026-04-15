from playwright.sync_api import sync_playwright
import time

def check_specific_issues():
    """Manually check the specific issues mentioned by user."""
    
    sites_to_check = [
        ("https://aleatulum.com/faq/", "Alea Tulum"),
        ("https://www.alpenvalley.com/", "Alpen Valley Mont Blanc"),
        ("https://www.aquabella.fr/official-faq", "Aquabella Aix En Provence"),
        ("https://www.universalbeachhotels.com/en/hoteles/universal-aquamarin-beach-houses", "Aquamarin Beach Houses Sant Elm"),
        ("https://www.universalbeachhotels.com/en/hoteles/universal-hotel-aquamarin", "Aquamarin St Elm")
    ]
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = context.new_page()
        
        for url, hotel_name in sites_to_check:
            print(f"\n{'='*60}")
            print(f"CHECKING: {hotel_name}")
            print(f"URL: {url}")
            print(f"{'='*60}")
            
            try:
                page.goto(url, timeout=30000)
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
                
                # Look for questions
                question_headings = page.evaluate("""() => {
                    const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                        .filter(el => el.textContent.includes('?'));
                    return questions.map(q => ({
                        text: q.textContent.trim(),
                        tagName: q.tagName.toUpperCase()
                    }));
                }""")
                
                print(f"\nQuestions found: {len(question_headings)}")
                for q in question_headings[:3]:
                    print(f"  {q['tagName']}: {q['text']}")
                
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
                
                # Check title format compliance
                title_lower = title.lower()
                hotel_name_lower = hotel_name.lower()
                
                faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']
                official_indicators = ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell']
                
                title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
                title_has_official = any(indicator in title_lower for indicator in official_indicators)
                title_has_hotel = any(word in title_lower for word in hotel_name_lower.split() if len(word) > 2)
                
                print(f"\nTitle Compliance Check:")
                print(f"  Has FAQ indicator: {title_has_faq}")
                print(f"  Has official indicator: {title_has_official}")
                print(f"  Has hotel name: {title_has_hotel}")
                
                # Check FAQ heading for compliance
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
                
            except Exception as e:
                print(f"ERROR: {str(e)}")
            
            print(f"\n{'-'*60}")
        
        browser.close()

if __name__ == "__main__":
    check_specific_issues()
