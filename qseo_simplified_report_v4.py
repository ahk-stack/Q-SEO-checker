import pandas as pd
import os
import time
from datetime import datetime
from typing import Dict
from qseo_comprehensive_browser import ComprehensiveQSEOBrowser

def analyze_faq_headings(page) -> Dict:
    """Analyze FAQ section for heading tags."""
    try:
        # Get all headings in the FAQ section
        headings = page.evaluate("""() => {
            const headings = [];
            for (let level = 1; level <= 6; level++) {
                const elements = Array.from(document.querySelectorAll(`h${level}`));
                elements.forEach(el => {
                    headings.push({
                        level: level,
                        text: el.textContent.trim(),
                        tagName: el.tagName.toLowerCase()
                    });
                });
            }
            return headings;
        }""")
        
        # Find FAQ section and analyze its headings
        faq_title_tag = 'Not Found'
        faq_questions_tag = 'Not Found'
        faq_title_text = ''
        
        # Look for FAQ patterns in headings
        faq_headings = []
        for h in headings:
            text_lower = h['text'].lower()
            # Check if heading contains FAQ terms
            if any(term in text_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                faq_headings.append(h)
                if not faq_title_text:
                    faq_title_text = h['text']
                    faq_title_tag = h['tagName'].upper()
        
        # Look for question headings (h2-h6 with ? marks)
        question_headings = []
        for h in headings:
            if h['level'] >= 2 and '?' in h['text']:
                question_headings.append(h)
                if faq_questions_tag == 'Not Found':
                    faq_questions_tag = h['tagName'].upper()
        
        # If no FAQ title found, check first heading if questions exist
        if not faq_headings and question_headings:
            # Check if there's a heading before the questions
            for h in headings:
                if h['level'] == 1 and h['text']:
                    faq_title_tag = h['tagName'].upper()
                    faq_title_text = h['text']
                    break
                elif h['level'] == 2 and h['text'] and not '?' in h['text']:
                    faq_title_tag = h['tagName'].upper()
                    faq_title_text = h['text']
                    break
        
        return {
            'title_tag': faq_title_tag,
            'questions_tag': faq_questions_tag,
            'title_text': faq_title_text
        }
        
    except Exception as e:
        print(f"Error analyzing FAQ headings: {str(e)}")
        return {
            'title_tag': 'Error',
            'questions_tag': 'Error',
            'title_text': ''
        }

def detect_watermark_multilingual(page) -> bool:
    """Detect watermark in multiple languages."""
    try:
        # Multilingual watermark texts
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
        
        # Check page text
        page_text = page.text_content('body').lower()
        
        for watermark in watermark_texts:
            if watermark.lower() in page_text:
                return True
        
        # Check specific elements
        elements_to_check = [
            ".qt-watermark", "#qt-watermark",
            ".quicktext-watermark", "#quicktext-watermark",
            "footer", ".footer", "#footer",
            "[class*='watermark']", "[id*='watermark']"
        ]
        
        for selector in elements_to_check:
            try:
                elements = page.locator(selector)
                for i in range(min(elements.count(), 5)):
                    element_text = elements.nth(i).text_content().lower()
                    for watermark in watermark_texts:
                        if watermark.lower() in element_text:
                            return True
            except:
                continue
        
        return False
        
    except Exception as e:
        print(f"Error detecting watermark: {str(e)}")
        return False

def find_faq_page_comprehensive(page, base_url: str) -> Dict:
    """Comprehensive FAQ page finding with better browsing."""
    result = {
        'faq_page_url': None,
        'faq_location': 'not_found',
        'faq_url_contains_faq': False,
        'faq_url_language_detected': '',
        'faq_found_by': None
    }
    
    try:
        # Enhanced FAQ URL patterns to try
        faq_patterns = [
            # English
            '/faq', '/faqs', '/f-a-q', '/f-a-q-s', '/frequently-asked-questions',
            '/official-faq', '/faq-official', '/official-faqs',
            '/help', '/support', '/questions', '/answers',
            # French
            '/faq', '/questions-frequentes', '/questions_frequentes',
            '/faq-officielle', '/faq-officiel', '/questions-officielles',
            '/aide', '/support', '/foire-aux-questions',
            # Spanish
            '/preguntas-frecuentes', '/preguntas_frecuentes', '/pf',
            '/faq-oficial', '/preguntas-oficiales', '/ayuda', '/soporte',
            # Italian
            '/domande-frequenti', '/domande_frequenti', '/faq-ufficiale',
            '/aiuto', '/supporto',
            # German
            '/haeufige-fragen', '/haeufige_fragen', '/faq-offiziell',
            '/hilfe', '/support',
            # Portuguese
            '/perguntas-frequentes', '/perguntas_frequentes', '/faq-oficial',
            '/ajuda', '/suporte'
        ]
        
        # Try each pattern
        for pattern in faq_patterns:
            faq_url = base_url.rstrip('/') + pattern
            try:
                # Check if URL exists
                response = page.request.get(faq_url, timeout=8000)
                if response.status == 200:
                    # Navigate to check content
                    page.goto(faq_url, timeout=12000)
                    time.sleep(2)
                    
                    # Check if page has FAQ content
                    page_text = page.text_content('body').lower()
                    faq_indicators = ['faq', 'question', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']
                    
                    if any(indicator in page_text for indicator in faq_indicators):
                        result.update({
                            'faq_page_url': faq_url,
                            'faq_location': 'dedicated_page',
                            'faq_url_contains_faq': True,
                            'faq_found_by': 'url_pattern'
                        })
                        return result
            except:
                continue
        
        return result
        
    except Exception as e:
        print(f"Error in comprehensive FAQ search: {str(e)}")
        return result

def generate_simplified_report_v4(input_file, output_dir=None, max_urls=10):
    """Generate simplified Q-SEO report with improved detection."""
    # Set output directory
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate output filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"qseo_simplified_report_v4_{timestamp}.xlsx")
    
    print(f"Simplified Q-SEO Report Generator v4 (Improved)")
    print(f"Reading URLs from: {input_file}")
    print(f"Results will be saved to: {output_file}")
    print("=" * 80)
    
    try:
        # Read the Excel file
        df = pd.read_excel(input_file)
        
        # Verify that 'URL' column exists
        url_column = next((col for col in df.columns if col.lower() == 'url'), None)
        if url_column is None:
            raise ValueError("No column named 'URL' found in the Excel file.")
        
        # Get hotel name column if it exists
        name_column = next((col for col in df.columns if 'name' in col.lower() and col.lower() != 'url'), None)
        
        # Prepare simplified results list
        simplified_results = []
        
        # Process each URL
        for idx, row in df.head(max_urls).iterrows():
            url = row[url_column]
            
            # Skip if URL is not a string or is empty
            if not isinstance(url, str) or not url.startswith(('http://', 'https://')):
                print(f"Skipping invalid URL at row {idx + 2}: {url}")
                continue
            
            # Get hotel name if available
            hotel_name = row[name_column] if name_column and name_column in row and pd.notna(row[name_column]) else ''
            
            print(f"\nAnalyzing {idx + 1}/{min(len(df), max_urls)}: {hotel_name or 'Unnamed Hotel'}")
            print(f"URL: {url}")
            
            try:
                # Use the comprehensive browser to analyze
                with ComprehensiveQSEOBrowser() as browser:
                    result = browser.comprehensive_browse_and_analyze(url, str(hotel_name) if pd.notna(hotel_name) else '')
                
                # Enhanced FAQ page search
                faq_search_result = find_faq_page_comprehensive(browser.page, url)
                if faq_search_result['faq_page_url']:
                    result.update(faq_search_result)
                
                # Enhanced watermark detection
                has_watermark = detect_watermark_multilingual(browser.page)
                result['has_watermark'] = has_watermark
                
                # Analyze FAQ heading tags correctly
                faq_title_tag = 'Not Found'
                faq_questions_tag = 'Not Found'
                faq_title_text = ''
                
                # If FAQ page was found and is different from main page, analyze it
                if result.get('faq_page_url') and result.get('faq_page_url') != url:
                    try:
                        with ComprehensiveQSEOBrowser() as faq_browser:
                            faq_browser.page.goto(result['faq_page_url'], timeout=30000)
                            time.sleep(2)
                            faq_analysis = analyze_faq_headings(faq_browser.page)
                            faq_title_tag = faq_analysis.get('title_tag', 'Not Found')
                            faq_questions_tag = faq_analysis.get('questions_tag', 'Not Found')
                            faq_title_text = faq_analysis.get('title_text', '')
                            # Re-check watermark on FAQ page
                            has_watermark = detect_watermark_multilingual(faq_browser.page)
                    except Exception as e:
                        print(f"  - Error analyzing FAQ page: {str(e)}")
                else:
                    # Analyze current page for FAQ content
                    if result.get('faq_location') == 'homepage':
                        try:
                            faq_analysis = analyze_faq_headings(browser.page)
                            faq_title_tag = faq_analysis.get('title_tag', 'Not Found')
                            faq_questions_tag = faq_analysis.get('questions_tag', 'Not Found')
                            faq_title_text = faq_analysis.get('title_text', '')
                        except Exception as e:
                            print(f"  - Error analyzing current page: {str(e)}")
                
                # Create simplified result
                simplified_result = {
                    'Website URL': url,
                    'Hotel Name': str(hotel_name) if pd.notna(hotel_name) else '',
                    'FAQ Page URL': result.get('faq_page_url', ''),
                    'FAQ Location': result.get('faq_location', 'not_found'),
                    'Watermark Status': 'Yes' if has_watermark else 'No',
                    'FAQ in Footer': 'Yes' if result.get('faq_in_footer') else 'No',
                    'FAQ Title H1 Tag': faq_title_tag,
                    'FAQ Questions H2 Tag': faq_questions_tag,
                    'FAQ Title Text': faq_title_text,
                    'URL Contains FAQ': 'Yes' if result.get('faq_url_contains_faq') else 'No',
                    'Title Format Correct': 'Yes' if result.get('title_has_faq') and result.get('title_has_official') else 'No'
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
                
                # Save progress after each URL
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
        
        # Final save with all results
        if simplified_results:
            # Create DataFrame with specific column order
            result_df = pd.DataFrame(simplified_results)
            
            # Define the exact column order you requested
            column_order = [
                'Website URL',
                'Hotel Name',
                'FAQ Page URL',
                'FAQ Location',
                'Watermark Status',
                'FAQ in Footer',
                'FAQ Title H1 Tag',
                'FAQ Questions H2 Tag',
                'FAQ Title Text',
                'URL Contains FAQ',
                'Title Format Correct'
            ]
            
            # Add error column if it exists
            if 'Error' in result_df.columns:
                column_order.append('Error')
            
            # Reorder columns
            result_df = result_df[column_order]
            
            # Save to Excel
            result_df.to_excel(output_file, index=False)
            
            print("\n" + "=" * 80)
            print(f"Simplified Report v4 Complete! Results saved to: {output_file}")
            
            # Print summary statistics
            print("\nSimplified Summary Statistics:")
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
    
    parser = argparse.ArgumentParser(description='Generate Simplified Q-SEO Report v4 (Improved)')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Project directory)')
    parser.add_argument('--max-urls', type=int, default=10, help='Maximum number of URLs to process (default: 10)')
    
    args = parser.parse_args()
    
    generate_simplified_report_v4(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
