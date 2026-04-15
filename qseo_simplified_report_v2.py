import pandas as pd
import os
import time
from datetime import datetime
from typing import Dict
from qseo_comprehensive_browser import ComprehensiveQSEOBrowser

def generate_simplified_report_v2(input_file, output_dir=None, max_urls=10):
    """
    Generate a simplified Q-SEO report with correct heading tag analysis.
    
    Args:
        input_file (str): Path to the input Excel file
        output_dir (str, optional): Directory to save results. Defaults to user's Downloads folder.
        max_urls (int, optional): Maximum number of URLs to process. Defaults to 10.
    """
    # Set output directory
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate output filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"qseo_simplified_report_v2_{timestamp}.xlsx")
    
    print(f"Simplified Q-SEO Report Generator v2")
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
                
                # Analyze FAQ heading tags correctly
                faq_title_tag = 'Not Found'
                faq_questions_tag = 'Not Found'
                faq_title_text = ''
                
                # If FAQ page was found and is different from main page, analyze it
                if result.get('faq_page_url') and result.get('faq_page_url') != url:
                    try:
                        browser.page.goto(result['faq_page_url'], timeout=30000)
                        time.sleep(2)
                        faq_analysis = browser._analyze_faq_headings()
                        faq_title_tag = faq_analysis.get('title_tag', 'Not Found')
                        faq_questions_tag = faq_analysis.get('questions_tag', 'Not Found')
                        faq_title_text = faq_analysis.get('title_text', '')
                    except Exception as e:
                        print(f"  - Error analyzing FAQ page headings: {str(e)}")
                else:
                    # Analyze current page for FAQ content
                    if result.get('faq_location') == 'homepage':
                        faq_analysis = browser._analyze_faq_headings()
                        faq_title_tag = faq_analysis.get('title_tag', 'Not Found')
                        faq_questions_tag = faq_analysis.get('questions_tag', 'Not Found')
                        faq_title_text = faq_analysis.get('title_text', '')
                
                # Create simplified result with correct heading tag analysis
                simplified_result = {
                    'Website URL': url,
                    'Hotel Name': str(hotel_name) if pd.notna(hotel_name) else '',
                    'FAQ Page URL': result.get('faq_page_url', ''),
                    'FAQ Location': result.get('faq_location', 'not_found'),
                    'Watermark Status': 'Yes' if result.get('has_watermark') else 'No',
                    'FAQ in Footer': 'Yes' if result.get('faq_in_footer') else 'No',
                    'FAQ Title H1 Tag': faq_title_tag,  # Whether FAQ title uses H1
                    'FAQ Questions H2 Tag': faq_questions_tag,  # Whether FAQ questions use H2
                    'FAQ Title Text': faq_title_text,  # Actual FAQ title text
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
            print(f"Simplified Report v2 Complete! Results saved to: {output_file}")
            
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

# Add the method to analyze FAQ headings correctly
class EnhancedQSEOBrowser(ComprehensiveQSEOBrowser):
    def _analyze_faq_headings(self) -> Dict:
        """Analyze FAQ section for heading tags."""
        try:
            # Get all headings in the FAQ section
            headings = self.page.evaluate("""() => {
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
            
            # Look for FAQ section
            faq_selectors = [
                '[class*="faq"]', '[id*="faq"]',
                '[class*="question"]', '[id*="question"]',
                '.faq-section', '#faq-section',
                '.faq-container', '#faq-container'
            ]
            
            faq_section = None
            for selector in faq_selectors:
                try:
                    element = self.page.locator(selector).first
                    if element.count() > 0:
                        faq_section = element
                        break
                except:
                    continue
            
            # If no explicit FAQ section, look for FAQ patterns in headings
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
            logger.warning(f"Error analyzing FAQ headings: {str(e)}")
            return {
                'title_tag': 'Error',
                'questions_tag': 'Error',
                'title_text': ''
            }

if __name__ == "__main__":
    import argparse
    import time
    
    parser = argparse.ArgumentParser(description='Generate Simplified Q-SEO Report v2')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Project directory)')
    parser.add_argument('--max-urls', type=int, default=10, help='Maximum number of URLs to process (default: 10)')
    
    args = parser.parse_args()
    
    generate_simplified_report_v2(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
