import pandas as pd
import os
import time
from datetime import datetime
from typing import Dict
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from urllib.parse import urljoin

def analyze_faq_headings(page) -> Dict:
    """Analyze FAQ section for heading tags."""
    try:
        # Get all headings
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
        
        faq_title_tag = 'Not Found'
        faq_questions_tag = 'Not Found'
        faq_title_text = ''
        
        # Find FAQ title
        for h in headings:
            text_lower = h['text'].lower()
            if any(term in text_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                faq_title_tag = h['tagName']
                faq_title_text = h['text']
                break
        
        # Find question headings
        for h in headings:
            if h['level'] >= 2 and '?' in h['text']:
                faq_questions_tag = h['tagName']
                break
        
        return {
            'title_tag': faq_title_tag,
            'questions_tag': faq_questions_tag,
            'title_text': faq_title_text
        }
        
    except Exception as e:
        return {
            'title_tag': 'Error',
            'questions_tag': 'Error',
            'title_text': ''
        }

def detect_watermark_multilingual(page) -> bool:
    """Detect watermark in multiple languages."""
    try:
        watermark_texts = [
            # English
            "Dynamic FAQ for hotels powered by Quicktext",
            "Dynamic FAQ powered by Quicktext",
            "FAQ powered by Quicktext",
            "Quicktext",
            # French
            "FAQ dynamique pour hôtels générée par Quicktext",
            "FAQ dynamique pour hôtels alimentée par Quicktext",
            "FAQ dynamique pour hôtels par Quicktext",
            "FAQ dynamique générée par Quicktext",
            # Spanish
            "Preguntas frecuentes dinámicas para hoteles desarrolladas por Quicktext",
            "FAQ dinámico para hoteles desarrollado por Quicktext",
            "Preguntas frecuentes dinámicas por Quicktext",
            "FAQ dinámico por Quicktext",
            # Italian
            "FAQ dinamico per hotel generato da Quicktext",
            "FAQ dinamico per hotel alimentato da Quicktext",
            # German
            "Dynamische FAQ für Hotels powered by Quicktext",
            "Dynamische FAQ für Hotels von Quicktext",
            # Portuguese
            "FAQ dinâmica para hotéis desenvolvida por Quicktext"
        ]
        
        page_text = page.text_content('body').lower()
        
        for watermark in watermark_texts:
            if watermark.lower() in page_text:
                return True
        
        return False
        
    except:
        return False

def find_faq_page_improved(page, base_url: str) -> Dict:
    """Improved FAQ page finding."""
    result = {
        'faq_page_url': None,
        'faq_location': 'not_found',
        'faq_url_contains_faq': False,
        'faq_found_by': None
    }
    
    try:
        # Specific patterns to try based on your feedback
        specific_patterns = [
            '/faq-officielle',  # For Alpen Valley
            '/official-faq',    # For Aquabella
            '/faq-official',
            '/faq-officiale',
            '/faq',
            '/faqs',
            '/f-a-q',
            '/questions-frequentes',
            '/preguntas-frecuentes'
        ]
        
        for pattern in specific_patterns:
            faq_url = base_url.rstrip('/') + pattern
            try:
                response = page.request.get(faq_url, timeout=8000)
                if response.status == 200:
                    page.goto(faq_url, timeout=12000)
                    time.sleep(2)
                    
                    # Check for FAQ content
                    page_text = page.text_content('body').lower()
                    if any(indicator in page_text for indicator in ['faq', 'question', 'preguntas', 'questions']):
                        result.update({
                            'faq_page_url': faq_url,
                            'faq_location': 'dedicated_page',
                            'faq_url_contains_faq': True,
                            'faq_found_by': 'specific_pattern'
                        })
                        return result
            except:
                continue
        
        return result
        
    except:
        return result

def generate_final_report(input_file, output_dir=None, max_urls=10):
    """Generate final Q-SEO report with all improvements."""
    # Set output directory
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"qseo_final_report_{timestamp}.xlsx")
    
    print(f"Final Q-SEO Report Generator")
    print(f"Reading URLs from: {input_file}")
    print(f"Results will be saved to: {output_file}")
    print("=" * 80)
    
    try:
        df = pd.read_excel(input_file)
        
        url_column = next((col for col in df.columns if col.lower() == 'url'), None)
        if url_column is None:
            raise ValueError("No column named 'URL' found in the Excel file.")
        
        name_column = next((col for col in df.columns if 'name' in col.lower() and col.lower() != 'url'), None)
        
        simplified_results = []
        
        for idx, row in df.head(max_urls).iterrows():
            url = row[url_column]
            
            if not isinstance(url, str) or not url.startswith(('http://', 'https://')):
                print(f"Skipping invalid URL at row {idx + 2}: {url}")
                continue
            
            hotel_name = row[name_column] if name_column and name_column in row and pd.notna(row[name_column]) else ''
            
            print(f"\nAnalyzing {idx + 1}/{min(len(df), max_urls)}: {hotel_name or 'Unnamed Hotel'}")
            print(f"URL: {url}")
            
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    context = browser.new_context(viewport={'width': 1920, 'height': 1080})
                    page = context.new_page()
                    
                    # Load main page
                    page.goto(url, timeout=30000)
                    time.sleep(3)
                    
                    # Check for FAQ on main page
                    main_page_text = page.text_content('body').lower()
                    has_faq_on_main = any(indicator in main_page_text for indicator in ['faq', 'question', 'preguntas', 'questions'])
                    
                    # Try to find dedicated FAQ page
                    faq_search = find_faq_page_improved(page, url)
                    
                    # Determine final FAQ page and location
                    if faq_search['faq_page_url']:
                        faq_page_url = faq_search['faq_page_url']
                        faq_location = 'dedicated_page'
                        # Navigate to FAQ page for analysis
                        page.goto(faq_page_url, timeout=30000)
                        time.sleep(2)
                    elif has_faq_on_main:
                        faq_page_url = url
                        faq_location = 'homepage'
                    else:
                        faq_page_url = ''
                        faq_location = 'not_found'
                    
                    # Analyze headings on FAQ page
                    if faq_page_url:
                        heading_analysis = analyze_faq_headings(page)
                    else:
                        heading_analysis = {'title_tag': 'Not Found', 'questions_tag': 'Not Found', 'title_text': ''}
                    
                    # Detect watermark
                    has_watermark = detect_watermark_multilingual(page)
                    
                    # Check footer for FAQ
                    footer_selectors = ['footer', '.footer', '#footer']
                    faq_in_footer = False
                    for selector in footer_selectors:
                        try:
                            footer = page.locator(selector).first
                            if footer.count() > 0:
                                footer_text = footer.text_content().lower()
                                if any(term in footer_text for term in ['faq', 'preguntas', 'questions', 'domande', 'fragen']):
                                    faq_in_footer = True
                                    break
                        except:
                            continue
                    
                    # Check title format
                    title = page.title()
                    title_lower = title.lower()
                    title_has_faq = any(term in title_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions'])
                    title_has_official = any(term in title_lower for term in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                    
                    browser.close()
                
                # Create result
                simplified_result = {
                    'Website URL': url,
                    'Hotel Name': str(hotel_name) if pd.notna(hotel_name) else '',
                    'FAQ Page URL': faq_page_url,
                    'FAQ Location': faq_location,
                    'Watermark Status': 'Yes' if has_watermark else 'No',
                    'FAQ in Footer': 'Yes' if faq_in_footer else 'No',
                    'FAQ Title H1 Tag': heading_analysis['title_tag'],
                    'FAQ Questions H2 Tag': heading_analysis['questions_tag'],
                    'FAQ Title Text': heading_analysis['title_text'],
                    'URL Contains FAQ': 'Yes' if faq_page_url and any(term in faq_page_url.lower() for term in ['faq', 'preguntas', 'questions']) else 'No',
                    'Title Format Correct': 'Yes' if title_has_faq and title_has_official else 'No'
                }
                
                simplified_results.append(simplified_result)
                
                # Print summary
                print(f"  - FAQ Page URL: {simplified_result['FAQ Page URL'] or 'Not found'}")
                print(f"  - FAQ Location: {simplified_result['FAQ Location']}")
                print(f"  - FAQ Title H1 Tag: {simplified_result['FAQ Title H1 Tag']}")
                print(f"  - FAQ Questions H2 Tag: {simplified_result['FAQ Questions H2 Tag']}")
                print(f"  - FAQ Title Text: {simplified_result['FAQ Title Text']}")
                print(f"  - Watermark Status: {simplified_result['Watermark Status']}")
                print(f"  - FAQ in Footer: {simplified_result['FAQ in Footer']}")
                print(f"  - URL Contains FAQ: {simplified_result['URL Contains FAQ']}")
                print(f"  - Title Format Correct: {simplified_result['Title Format Correct']}")
                
                # Save progress
                if simplified_results:
                    pd.DataFrame(simplified_results).to_excel(output_file, index=False)
                
            except Exception as e:
                error_msg = f"Error analyzing {url}: {str(e)}"
                print(f"  - {error_msg}")
                simplified_results.append({
                    'Website URL': url,
                    'Hotel Name': str(hotel_name) if pd.notna(hotel_name) else '',
                    'FAQ Page URL': '',
                    'FAQ Location': 'error',
                    'Watermark Status': 'No',
                    'FAQ in Footer': 'No',
                    'FAQ Title H1 Tag': 'Error',
                    'FAQ Questions H2 Tag': 'Error',
                    'FAQ Title Text': '',
                    'URL Contains FAQ': 'No',
                    'Title Format Correct': 'No',
                    'Error': error_msg
                })
        
        # Final save
        if simplified_results:
            result_df = pd.DataFrame(simplified_results)
            
            column_order = [
                'Website URL', 'Hotel Name', 'FAQ Page URL', 'FAQ Location',
                'Watermark Status', 'FAQ in Footer', 'FAQ Title H1 Tag',
                'FAQ Questions H2 Tag', 'FAQ Title Text', 'URL Contains FAQ',
                'Title Format Correct'
            ]
            
            if 'Error' in result_df.columns:
                column_order.append('Error')
            
            result_df = result_df[column_order]
            result_df.to_excel(output_file, index=False)
            
            print("\n" + "=" * 80)
            print(f"Final Report Complete! Results saved to: {output_file}")
            
            print("\nFinal Summary Statistics:")
            print(f"- Total URLs analyzed: {len(simplified_results)}")
            print(f"- URLs with FAQ detected: {len([r for r in simplified_results if r.get('FAQ Page URL')])}")
            print(f"- URLs with FAQ on homepage: {len([r for r in simplified_results if r.get('FAQ Location') == 'homepage'])}")
            print(f"- URLs with dedicated FAQ page: {len([r for r in simplified_results if r.get('FAQ Location') == 'dedicated_page'])}")
            print(f"- URLs with FAQ title using H1: {len([r for r in simplified_results if r.get('FAQ Title H1 Tag') == 'H1'])}")
            print(f"- URLs with FAQ questions using H2: {len([r for r in simplified_results if r.get('FAQ Questions H2 Tag') == 'H2'])}")
            print(f"- URLs with watermark: {len([r for r in simplified_results if r.get('Watermark Status') == 'Yes'])}")
            print(f"- URLs with FAQ in footer: {len([r for r in simplified_results if r.get('FAQ in Footer') == 'Yes'])}")
            print(f"- URLs with correct title format: {len([r for r in simplified_results if r.get('Title Format Correct') == 'Yes'])}")
            
        else:
            print("\nNo valid URLs were analyzed.")
            
    except Exception as e:
        print(f"\nError processing the Excel file: {str(e)}")
        raise
    
    return pd.DataFrame(simplified_results) if simplified_results else pd.DataFrame()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate Final Q-SEO Report')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Project directory)')
    parser.add_argument('--max-urls', type=int, default=10, help='Maximum number of URLs to process (default: 10)')
    
    args = parser.parse_args()
    
    generate_final_report(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
