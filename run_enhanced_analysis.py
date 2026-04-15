import pandas as pd
import os
from datetime import datetime
from qseo_analyzer_enhanced_v2 import analyze_hotel_website_enhanced

def run_enhanced_analysis(input_file, output_dir=None, max_urls=10):
    """
    Run enhanced Q-SEO analysis on URLs from Excel file.
    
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
    output_file = os.path.join(output_dir, f"qseo_enhanced_analysis_{timestamp}.xlsx")
    
    print(f"Enhanced Q-SEO Analysis")
    print(f"Reading URLs from: {input_file}")
    print(f"Results will be saved to: {output_file}")
    print("=" * 80)
    
    try:
        # Read the Excel file
        df = pd.read_excel(input_file)
        
        # Verify that 'URL' column exists (case-insensitive check)
        url_column = next((col for col in df.columns if col.lower() == 'url'), None)
        if url_column is None:
            raise ValueError("No column named 'URL' found in the Excel file.")
        
        # Get hotel name column if it exists
        name_column = next((col for col in df.columns if 'name' in col.lower() and col.lower() != 'url'), None)
        
        # Prepare results list
        results = []
        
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
                # Analyze the URL with enhanced detection
                result = analyze_hotel_website_enhanced(url, str(hotel_name) if pd.notna(hotel_name) else '')
                
                # Add original row data to results
                result.update({
                    'original_row_index': idx,
                    **{f'original_{col}': row[col] for col in df.columns if col not in [url_column, name_column]}
                })
                
                results.append(result)
                
                # Print enhanced summary
                print(f"  - FAQ Found: {'Yes' if result.get('faq_page_url') else 'No'}")
                if result.get('faq_page_url'):
                    print(f"  - FAQ Location: {result.get('faq_location', 'Unknown')}")
                    print(f"  - FAQ URL: {result.get('faq_page_url')}")
                    if result.get('faq_url_language_detected'):
                        print(f"  - FAQ Language: {result.get('faq_url_language_detected')}")
                print(f"  - Title Format: {'Correct' if result.get('title_correct_format') else 'Incorrect'}")
                print(f"  - Title Has FAQ: {'Yes' if result.get('title_has_faq') else 'No'}")
                print(f"  - Title Has Official: {'Yes' if result.get('title_has_official') else 'No'}")
                print(f"  - Questions Found: {result.get('faq_question_count', 0)}")
                print(f"  - H1 Tag: {result.get('h1_text', 'None')}")
                print(f"  - H2 Tag: {result.get('h2_text', 'None')}")
                print(f"  - H3 Tag: {result.get('h3_text', 'None')}")
                print(f"  - H5 Tag: {result.get('h5_text', 'None')}")
                print(f"  - Quicktext Script: {'Yes' if result.get('has_quicktext_script') else 'No'}")
                print(f"  - Watermark: {'Yes' if result.get('has_watermark') else 'No'}")
                print(f"  - FAQ in Footer: {'Yes' if result.get('faq_in_footer') else 'No'}")
                
                # Save progress after each URL
                if results:
                    pd.DataFrame(results).to_excel(output_file, index=False)
                
            except Exception as e:
                error_msg = f"Error analyzing {url}: {str(e)}"
                print(f"  - {error_msg}")
                results.append({
                    'url': url,
                    'hotel_name': str(hotel_name) if pd.notna(hotel_name) else '',
                    'error': error_msg,
                    'timestamp': datetime.now().isoformat(),
                    'original_row_index': idx,
                    **{f'original_{col}': row[col] for col in df.columns if col not in [url_column, name_column]}
                })
        
        # Final save with all results
        if results:
            result_df = pd.DataFrame(results)
            
            # Reorder columns to put important ones first
            column_order = [
                'original_row_index', 'url', 'hotel_name', 'faq_page_url', 'faq_location',
                'faq_url_language_detected', 'title_correct_format', 'title_actual',
                'title_has_faq', 'title_has_official', 'title_has_hotel_name',
                'h1_count', 'h1_text', 'h2_count', 'h2_text', 'h3_count', 'h3_text',
                'h4_count', 'h4_text', 'h5_count', 'h5_text', 'h6_count', 'h6_text',
                'has_h1', 'has_h2_questions', 'faq_question_count',
                'has_quicktext_script', 'has_watermark', 'faq_in_footer', 'faq_url_contains_faq',
                'error', 'timestamp'
            ]
            
            # Add any remaining columns that weren't explicitly ordered
            remaining_columns = [col for col in result_df.columns if col not in column_order]
            final_columns = column_order + remaining_columns
            
            result_df = result_df[final_columns]
            result_df.to_excel(output_file, index=False)
            
            print("\n" + "=" * 80)
            print(f"Enhanced Analysis Complete! Results saved to: {output_file}")
            
            # Print enhanced summary statistics
            print("\nEnhanced Summary Statistics:")
            print(f"- Total URLs analyzed: {len(results)}")
            print(f"- URLs with FAQ detected: {len([r for r in results if r.get('faq_page_url')])}")
            print(f"- URLs with FAQ in homepage: {len([r for r in results if r.get('faq_location') == 'current_page'])}")
            print(f"- URLs with dedicated FAQ page: {len([r for r in results if r.get('faq_location') == 'dedicated_page'])}")
            print(f"- URLs with correct title format: {len([r for r in results if r.get('title_correct_format')])}")
            print(f"- URLs with FAQ in title: {len([r for r in results if r.get('title_has_faq')])}")
            print(f"- URLs with 'Official' in title: {len([r for r in results if r.get('title_has_official')])}")
            print(f"- URLs with Quicktext script: {len([r for r in results if r.get('has_quicktext_script')])}")
            print(f"- URLs with watermark: {len([r for r in results if r.get('has_watermark')])}")
            
            # Language distribution
            faq_languages = [r.get('faq_url_language_detected') for r in results if r.get('faq_url_language_detected')]
            if faq_languages:
                print("\nFAQ Language Distribution:")
                for lang in set(faq_languages):
                    print(f"- {lang}: {faq_languages.count(lang)} URLs")
            
        else:
            print("\nNo valid URLs were analyzed.")
            
    except Exception as e:
        print(f"\nError processing the Excel file: {str(e)}")
        raise

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Enhanced Q-SEO Analysis')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Downloads folder)')
    parser.add_argument('--max-urls', type=int, default=10, help='Maximum number of URLs to process (default: 10)')
    
    args = parser.parse_args()
    
    run_enhanced_analysis(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
