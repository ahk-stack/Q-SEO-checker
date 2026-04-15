import pandas as pd
import os
import time
from datetime import datetime
from playwright.sync_api import sync_playwright

def deep_faq_search(url, hotel_name=''):
    """Deep search for FAQ pages on specific websites."""
    result = {
        'Website URL': url,
        'Hotel Name': hotel_name,
        'FAQ Page URL': '',
        'FAQ Location': 'not_found',
        'Watermark Status': 'No',
        'FAQ in Footer': 'No',
        'FAQ Title H1 Tag': 'Not Found',
        'FAQ Questions H2 Tag': 'Not Found',
        'FAQ Title Text': '',
        'URL Contains FAQ': 'No',
        'Title Format Correct': 'No',
        'Notes': '',
        'Links_Checked': []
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
            
            # Check for FAQ content on main page first
            page_text = page.text_content('body').lower()
            
            # Get all links on the page
            links = page.evaluate("""() => {
                const links = Array.from(document.querySelectorAll('a[href]'));
                return links.map(link => ({
                    href: link.href,
                    text: link.textContent.trim().toLowerCase(),
                    selector: link.getAttribute('class') || ''
                }));
            }""")
            
            print(f"  Found {len(links)} total links")
            
            # Check each link thoroughly for FAQ
            faq_links_found = []
            
            for link in links:
                href = link['href']
                text = link['text']
                
                # Skip empty links and external non-FAQ links
                if not href or not text:
                    continue
                
                # Check for FAQ indicators in text
                faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas', 'aide', 'help', 'support']
                
                if any(indicator in text for indicator in faq_indicators):
                    faq_links_found.append(link)
                    print(f"  Potential FAQ link: '{text}' -> {href}")
                    result['Links_Checked'].append(f"'{text}' -> {href}")
                    
                    # Try to visit this link
                    try:
                        print(f"    Checking accessibility...")
                        response = page.request.get(href, timeout=8000)
                        if response.status == 200:
                            print(f"    Accessible, checking content...")
                            
                            # Navigate to check content
                            current_url = page.url
                            page.goto(href, timeout=15000)
                            time.sleep(3)
                            
                            # Check if this page has FAQ content
                            faq_page_text = page.text_content('body').lower()
                            
                            # Look for FAQ indicators on the page
                            page_has_faq = any(indicator in faq_page_text for indicator in faq_indicators)
                            
                            # Look for questions (headings with ?)
                            question_elements = page.evaluate("""() => {
                                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => el.textContent.includes('?'));
                                return questions.length;
                            }""")
                            
                            # Look for FAQ headings
                            faq_headings = page.evaluate("""() => {
                                const headings = [];
                                for (let level = 1; level <= 6; level++) {
                                    const elements = Array.from(document.querySelectorAll(`h${level}`));
                                    elements.forEach(el => {
                                        const text = el.textContent.trim().toLowerCase();
                                        if (text.includes('faq') || text.includes('preguntas') || text.includes('questions') || 
                                            text.includes('domande') || text.includes('fragen') || text.includes('perguntas')) {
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
                            
                            if page_has_faq or question_elements > 0 or faq_headings:
                                print(f"    *** FOUND REAL FAQ PAGE! ***")
                                print(f"    Page has FAQ indicators: {page_has_faq}")
                                print(f"    Questions found: {question_elements}")
                                print(f"    FAQ headings: {len(faq_headings)}")
                                
                                result['FAQ Page URL'] = href
                                result['FAQ Location'] = 'dedicated_page'
                                result['URL Contains FAQ'] = 'Yes'
                                
                                # Analyze headings on FAQ page
                                if faq_headings:
                                    result['FAQ Title H1 Tag'] = faq_headings[0]['tagName']
                                    result['FAQ Title Text'] = faq_headings[0]['text']
                                
                                # Check for questions
                                if question_elements > 0:
                                    questions = page.evaluate("""() => {
                                        const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                            .filter(el => el.textContent.includes('?'));
                                        return questions.map(q => ({
                                            text: q.textContent.trim(),
                                            tagName: q.tagName.toUpperCase()
                                        }));
                                    }""")
                                    if questions:
                                        result['FAQ Questions H2 Tag'] = questions[0]['tagName']
                                
                                # Check for watermark
                                watermark_texts = [
                                    "Dynamic FAQ for hotels powered by Quicktext",
                                    "FAQ dynamique pour hôtels générée par Quicktext",
                                    "Preguntas frecuentes dinámicas para hoteles desarrolladas por Quicktext"
                                ]
                                
                                for watermark in watermark_texts:
                                    if watermark.lower() in faq_page_text:
                                        print(f"    Found watermark: {watermark}")
                                        result['Watermark Status'] = 'Yes'
                                        break
                                
                                page.goto(current_url)  # Go back
                                break
                            else:
                                print(f"    Not a FAQ page, going back...")
                                page.goto(current_url)
                        else:
                            print(f"    Link returned status {response.status}")
                    except Exception as e:
                        print(f"    Error checking link: {str(e)}")
                        continue
            
            # If no dedicated FAQ page found, check if FAQ is on homepage
            if not result['FAQ Page URL']:
                # Check homepage for FAQ content
                homepage_headings = page.evaluate("""() => {
                    const headings = [];
                    for (let level = 1; level <= 6; level++) {
                        const elements = Array.from(document.querySelectorAll(`h${level}`));
                        elements.forEach(el => {
                            const text = el.textContent.trim().toLowerCase();
                            if (text.includes('faq') || text.includes('preguntas') || text.includes('questions') || 
                                text.includes('domande') || text.includes('fragen') || text.includes('perguntas')) {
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
                
                homepage_questions = page.evaluate("""() => {
                    const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                        .filter(el => el.textContent.includes('?'));
                    return questions.length;
                }""")
                
                if homepage_headings or homepage_questions > 0:
                    result['FAQ Page URL'] = url
                    result['FAQ Location'] = 'homepage'
                    result['Notes'] = 'FAQ content found on main page'
                    
                    if homepage_headings:
                        result['FAQ Title H1 Tag'] = homepage_headings[0]['tagName']
                        result['FAQ Title Text'] = homepage_headings[0]['text']
                    
                    if homepage_questions > 0:
                        questions = page.evaluate("""() => {
                            const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                .filter(el => el.textContent.includes('?'));
                            return questions.map(q => ({
                                text: q.textContent.trim(),
                                tagName: q.tagName.toUpperCase()
                            }));
                        }""")
                        if questions:
                            result['FAQ Questions H2 Tag'] = questions[0]['tagName']
            
            # Check footer for FAQ
            footer_selectors = ['footer', '.footer', '#footer']
            for selector in footer_selectors:
                try:
                    footer = page.locator(selector).first
                    if footer.count() > 0:
                        footer_text = footer.text_content().lower()
                        if any(term in footer_text for term in faq_indicators):
                            print(f"  Found FAQ in footer")
                            result['FAQ in Footer'] = 'Yes'
                            break
                except:
                    continue
            
            # Check title format
            title_lower = title.lower()
            title_has_faq = any(term in title_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions'])
            title_has_official = any(term in title_lower for term in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
            
            if title_has_faq and title_has_official:
                result['Title Format Correct'] = 'Yes'
            
            if not result['FAQ Page URL']:
                result['Notes'] = f"No FAQ found. Checked {len(faq_links_found)} potential links: {', '.join([link['text'] for link in faq_links_found])}"
            
            browser.close()
            
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
    
    return result

def check_specific_sites():
    """Check the specific sites mentioned by the user."""
    sites_to_check = [
        ("https://www.alpenvalley.com/", "Alpen Valley Mont Blanc"),
        ("https://www.aquabella.fr/fr/", "Aquabella Aix En Provence")
    ]
    
    results = []
    
    print("Deep FAQ Search for Specific Sites")
    print("=" * 80)
    
    for url, name in sites_to_check:
        print(f"\nChecking: {name}")
        print("-" * 50)
        
        result = deep_faq_search(url, name)
        results.append(result)
        
        # Print summary
        print(f"\n  Summary:")
        print(f"  - FAQ Page URL: {result['FAQ Page URL'] or 'Not found'}")
        print(f"  - FAQ Location: {result['FAQ Location']}")
        print(f"  - FAQ Title H1 Tag: {result['FAQ Title H1 Tag']}")
        print(f"  - FAQ Questions H2 Tag: {result['FAQ Questions H2 Tag']}")
        print(f"  - FAQ Title Text: {result['FAQ Title Text']}")
        print(f"  - Watermark Status: {result['Watermark Status']}")
        print(f"  - FAQ in Footer: {result['FAQ in Footer']}")
        print(f"  - URL Contains FAQ: {result['URL Contains FAQ']}")
        print(f"  - Title Format Correct: {result['Title Format Correct']}")
        print(f"  - Notes: {result['Notes']}")
        if result['Links_Checked']:
            print(f"  - Links Checked: {len(result['Links_Checked'])}")
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"specific_sites_check_{timestamp}.xlsx"
    
    if results:
        df = pd.DataFrame(results)
        df.to_excel(output_file, index=False)
        print(f"\nResults saved to: {output_file}")
    
    return results

if __name__ == "__main__":
    check_specific_sites()
