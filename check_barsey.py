from playwright.sync_api import sync_playwright
import time

def check_barsey_faq():
    """Find the dedicated FAQ page for Barsey by Warwick."""
    url = "https://www.warwickhotels.com/hotel-barsey-by-warwick/"
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = context.new_page()
        
        print(f"Checking Barsey by Warwick: {url}")
        page.goto(url, timeout=30000)
        time.sleep(3)
        
        # Get all links
        links = page.evaluate("""() => {
            const links = Array.from(document.querySelectorAll('a[href]'));
            return links.map(link => ({
                href: link.href,
                text: link.textContent.trim().toLowerCase()
            }));
        }""")
        
        print(f"Found {len(links)} links")
        
        # Look for FAQ links
        faq_links = []
        for link in links:
            text = link['text']
            href = link['href']
            
            if any(term in text for term in ['faq', 'f.a.q', 'questions', 'frequently']):
                faq_links.append(link)
                print(f"Potential FAQ link: '{text}' -> {href}")
                
                # Try to visit
                try:
                    response = page.request.get(href, timeout=5000)
                    if response.status == 200:
                        print(f"  Accessible, checking content...")
                        
                        current_url = page.url
                        page.goto(href, timeout=10000)
                        time.sleep(2)
                        
                        # Check if it's a FAQ page
                        page_text = page.text_content('body').lower()
                        if any(indicator in page_text for indicator in ['faq', 'f.a.q', 'questions', 'frequently']):
                            print(f"  *** FOUND FAQ PAGE: {href} ***")
                            
                            # Get headings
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
                            
                            print(f"  Headings on FAQ page:")
                            for h in headings:
                                print(f"    {h['tagName']}: {h['text']}")
                            
                            # Check for questions
                            questions = [h for h in headings if '?' in h['text']]
                            print(f"  Questions found: {len(questions)}")
                            for q in questions:
                                print(f"    {q['tagName']}: {q['text']}")
                            
                            break
                        else:
                            print(f"  Not a FAQ page")
                            page.goto(current_url)
                    else:
                        print(f"  Status: {response.status}")
                except Exception as e:
                    print(f"  Error: {str(e)}")
        
        browser.close()

if __name__ == "__main__":
    check_barsey_faq()
