import pandas as pd
import os
import time
from datetime import datetime
from playwright.sync_api import sync_playwright

def corrected_manual_check(url, hotel_name=''):
    """Corrected manual check that prioritizes homepage content."""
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
        'Notes': ''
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
            
            # Check for FAQ content on main page FIRST
            page_text = page.text_content('body').lower()
            
            # Look for FAQ sections on homepage
            faq_found_on_homepage = False
            
            # Check for FAQ headings on homepage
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
            
            print(f"  Found {len(headings)} headings on homepage")
            
            # Check each heading for FAQ content
            for h in headings:
                text_lower = h['text'].lower()
                if any(term in text_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                    print(f"  Found FAQ heading on homepage: {h['text']} ({h['tagName']})")
                    result['FAQ Title H1 Tag'] = h['tagName']
                    result['FAQ Title Text'] = h['text']
                    faq_found_on_homepage = True
                    break
            
            # Look for questions on homepage (headings with ?)
            question_headings = [h for h in headings if '?' in h['text']]
            if question_headings:
                print(f"  Found {len(question_headings)} question headings on homepage")
                first_question = question_headings[0]
                result['FAQ Questions H2 Tag'] = first_question['tagName']
                faq_found_on_homepage = True
            
            # If FAQ found on homepage, that's our answer
            if faq_found_on_homepage:
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = 'FAQ content found on main page'
                print(f"  FAQ found on homepage!")
            else:
                # Only if NO FAQ on homepage, then look for dedicated FAQ pages
                print(f"  No FAQ found on homepage, looking for dedicated FAQ pages...")
                
                # Check footer for FAQ links
                footer_selectors = ['footer', '.footer', '#footer']
                for selector in footer_selectors:
                    try:
                        footer = page.locator(selector).first
                        if footer.count() > 0:
                            footer_text = footer.text_content().lower()
                            if any(term in footer_text for term in ['faq', 'preguntas', 'questions', 'domande', 'fragen']):
                                print(f"  Found FAQ in footer")
                                result['FAQ in Footer'] = 'Yes'
                                break
                    except:
                        continue
                
                # Look for actual FAQ links on the page (but ignore Quicktext links)
                links = page.evaluate("""() => {
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim().toLowerCase()
                    }));
                }""")
                
                print(f"  Found {len(links)} links")
                
                # Check each link for FAQ (but skip Quicktext links)
                for link in links:
                    href = link['href']
                    text = link['text']
                    
                    # Skip Quicktext links
                    if 'quicktext.im' in href:
                        print(f"  Skipping Quicktext link: {text} -> {href}")
                        continue
                    
                    if any(term in text for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                        print(f"  Found non-Quicktext FAQ link: {text} -> {href}")
                        
                        # Try to visit this link
                        try:
                            print(f"    Checking if {href} is accessible...")
                            response = page.request.get(href, timeout=5000)
                            if response.status == 200:
                                print(f"    Link is accessible, checking content...")
                                
                                # Navigate to check content
                                current_url = page.url
                                page.goto(href, timeout=10000)
                                time.sleep(2)
                                
                                # Check if this page has FAQ content
                                faq_page_text = page.text_content('body').lower()
                                if any(indicator in faq_page_text for indicator in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                                    print(f"    This is a real FAQ page!")
                                    result['FAQ Page URL'] = href
                                    result['FAQ Location'] = 'dedicated_page'
                                    result['URL Contains FAQ'] = 'Yes'
                                    
                                    # Analyze headings on FAQ page
                                    faq_headings = page.evaluate("""() => {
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
                                    
                                    for h in faq_headings:
                                        text_lower = h['text'].lower()
                                        if any(term in text_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                                            result['FAQ Title H1 Tag'] = h['tagName']
                                            result['FAQ Title Text'] = h['text']
                                            break
                                    
                                    faq_questions = [h for h in faq_headings if '?' in h['text']]
                                    if faq_questions:
                                        result['FAQ Questions H2 Tag'] = faq_questions[0]['tagName']
                                    
                                    page.goto(current_url)  # Go back
                                    break
                                else:
                                    print(f"    Not a FAQ page, going back...")
                                    page.goto(current_url)
                            else:
                                print(f"    Link returned status {response.status}")
                        except Exception as e:
                            print(f"    Error checking link: {str(e)}")
            
            # Check for watermark
            watermark_texts = [
                "Dynamic FAQ for hotels powered by Quicktext",
                "FAQ dynamique pour hôtels générée par Quicktext",
                "Preguntas frecuentes dinámicas para hoteles desarrolladas por Quicktext"
            ]
            
            for watermark in watermark_texts:
                if watermark.lower() in page_text:
                    print(f"  Found watermark: {watermark}")
                    result['Watermark Status'] = 'Yes'
                    break
            
            # Check title format
            title_lower = title.lower()
            title_has_faq = any(term in title_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions'])
            title_has_official = any(term in title_lower for term in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
            
            if title_has_faq and title_has_official:
                result['Title Format Correct'] = 'Yes'
            
            browser.close()
            
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
    
    return result

def generate_corrected_report(input_file, output_dir=None, max_urls=15):
    """Generate corrected Q-SEO report."""
    # Set output directory
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"qseo_corrected_report_{timestamp}.xlsx")
    
    print(f"Corrected Q-SEO Report Generator")
    print(f"Reading URLs from: {input_file}")
    print(f"Results will be saved to: {output_file}")
    print("=" * 80)
    
    try:
        df = pd.read_excel(input_file)
        
        url_column = next((col for col in df.columns if col.lower() == 'url'), None)
        if url_column is None:
            raise ValueError("No column named 'URL' found in the Excel file.")
        
        name_column = next((col for col in df.columns if 'name' in col.lower() and col.lower() != 'url'), None)
        
        results = []
        
        for idx, row in df.head(max_urls).iterrows():
            url = row[url_column]
            
            if not isinstance(url, str) or not url.startswith(('http://', 'https://')):
                print(f"\nSkipping invalid URL at row {idx + 2}: {url}")
                continue
            
            hotel_name = row[name_column] if name_column and name_column in row and pd.notna(row[name_column]) else ''
            
            print(f"\n{idx + 1}/{min(len(df), max_urls)}: {hotel_name or 'Unnamed Hotel'}")
            print("=" * 50)
            
            result = corrected_manual_check(url, str(hotel_name) if pd.notna(hotel_name) else '')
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
            if result['Notes']:
                print(f"  - Notes: {result['Notes']}")
            
            # Save progress
            if results:
                pd.DataFrame(results).to_excel(output_file, index=False)
        
        # Final save
        if results:
            result_df = pd.DataFrame(results)
            
            column_order = [
                'Website URL', 'Hotel Name', 'FAQ Page URL', 'FAQ Location',
                'Watermark Status', 'FAQ in Footer', 'FAQ Title H1 Tag',
                'FAQ Questions H2 Tag', 'FAQ Title Text', 'URL Contains FAQ',
                'Title Format Correct', 'Notes'
            ]
            
            result_df = result_df[column_order]
            result_df.to_excel(output_file, index=False)
            
            print("\n" + "=" * 80)
            print(f"Corrected Report Complete! Results saved to: {output_file}")
            
            print("\nCorrected Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Generate Corrected Q-SEO Report')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Project directory)')
    parser.add_argument('--max-urls', type=int, default=15, help='Maximum number of URLs to process (default: 15)')
    
    args = parser.parse_args()
    
    generate_corrected_report(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
