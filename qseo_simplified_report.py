import pandas as pd
import os
from datetime import datetime
from qseo_comprehensive_browser import analyze_website_comprehensive

def generate_simplified_report(input_file, output_dir=None, max_urls=10):
    """
    Generate a simplified Q-SEO report with only the required columns.
    
    Args:
        input_file (str): Path to the input Excel file
        output_dir (str, optional): Directory to save results. Defaults to user's Downloads folder.
        max_urls (int, optional): Maximum number of URLs to process. Defaults to 10.
    """
    # Set output directory
    if output_dir is None:
        output_dir = os.path.expanduser("~/Downloads")
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate output filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"qseo_simplified_report_{timestamp}.xlsx")
    
    print(f"Simplified Q-SEO Report Generator")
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
                # Analyze the website
                result = analyze_website_comprehensive(url, str(hotel_name) if pd.notna(hotel_name) else '')
                
                # Create simplified result with only required columns
                simplified_result = {
                    'Website URL': .
                           
        # Final;: url,

                    .get('hotel domen', '')
                }
                
__;: url
                }
                
               O: url
               人员进行
               ;: url")}
                
               .
                
                .get('.
                
                .get('T
                
                [];: urlSimplified result withSub
                
               
                #, result.get  'FAQ Page URL': result.get('faq_page_url', ''),
                    'FAQ Location': result.get('faq_location', 'not_found'),
                    'Watermark Status': 'Yes' if result.get('has_watermark') else 'No',
                    'FAQ in Footer': 'Yes' if result.get('faq_in_footer') else 'No',
                    'H1 Tag Status': result.get('h1_text', ''),
                    'H2 Tag Status': result.get('h2_text', ''),
                    'URL Contains FAQ': 'Yes' if result.get('faq_url_contains_faq') else 'No',
                    'Title Format Correct': 'Yes' if result.get('title_has_faq') and result.get('title_has_official') else 'No'
                }
                
                simplified_results.append(simplified_result)
                
                # Print summary
                print(f"  - FAQ Page URL: {simplified_result['FAQ Page URL'] or 'Not found'}")
                print(f"  - FAQ Location: {simplified_result['FAQ Location']}")
                print(f"  - Watermark.")]
                
                 - FAQ in  {simplified.
                
                print(f"  - H1 Tag: {simplified_result['H1 Tag Status']}")
                print(f"  - H2 Tag: {simplified_result['H2 Tag Status']}")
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
                    'H1 Tag Status': '',
                    'H2 Tag Status': '',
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
                'H1 Tag Status',
                'H2 Tag Status',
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
            print(f"Simplified Report Complete! Results saved to: {output_file}")
            
            # Print summary statistics
            print("\nSimplified Summary Statistics:")
            print(f"- Total URLs analyzed: {len(simplified_results)}")
            print(f"- URLs with FAQ detected: {len([r for r in simplified_results if r.get('FAQ Page URL')])}")
            print(f"- URLs with FAQ on homepage: {len([r for r in simplified_results if r.get('FAQ Location') == 'homepage'])}")
            print(f"- URLs with dedicated FAQ page: {len([r for r in simplified_results if r.get('FAQ Location') == 'dedicated_page'])}")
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
    
    parser = argparse.ArgumentParser(description='Generate Simplified Q-SEO Report')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Downloads folder)')
    parser.add_argument('--max-urls', type=int, default=10, help='Maximum number of URLs to process (default: 10)')
    
    args = parser.parse_args()
    
    generate_simplified_report(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
