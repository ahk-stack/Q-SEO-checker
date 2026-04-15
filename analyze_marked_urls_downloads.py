import pandas as pd
import os
from qseo_analyzer_v4_final import analyze_hotel_website_comprehensive
from pathlib import Path

def load_marked_urls(file_path):
    """Load URLs from the Excel file where errors were marked"""
    try:
        # Read the Excel file
        df = pd.read_excel(file_path)
        
        # For testing, let's take the first 5 rows where there might be issues
        # In a real scenario, you'd filter for the marked rows specifically
        sample_df = df.head(5)
        
        # Extract URLs and hotel names
        urls_to_analyze = []
        for idx, row in sample_df.iterrows():
            try:
                url = row['URL']  # Assuming 'URL' is the column name
                hotel_name = row.get('hotel_name', f'Hotel {idx+1}')  # Adjust column name as needed
                
                if pd.notna(url) and isinstance(url, str) and url.startswith('http'):
                    urls_to_analyze.append({
                        'hotel_name': hotel_name,
                        'url': url,
                        'row_number': idx + 2  # +2 because Excel is 1-based and we have a header
                    })
            except Exception as e:
                print(f"Error processing row {idx}: {str(e)}")
        
        return urls_to_analyze
    
    except Exception as e:
        print(f"Error loading marked URLs: {str(e)}")
        return []

def analyze_marked_urls():
    """Analyze the URLs that were marked in the Excel file"""
    # Path to the input Excel file
    input_excel = r"C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx"
    
    # Output will be saved to Downloads folder
    downloads_path = str(Path.home() / 'Downloads')
    output_file = os.path.join(downloads_path, f"marked_urls_analysis_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
    
    if not os.path.exists(input_excel):
        print(f"Error: File not found: {input_excel}")
        return
    
    print(f"Loading marked URLs from: {input_excel}")
    print(f"Results will be saved to: {output_file}\n")
    
    urls = load_marked_urls(input_excel)
    
    if not urls:
        print("No valid URLs found to analyze.")
        return
    
    print(f"Found {len(urls)} URLs to analyze. Starting analysis...\n")
    
    all_results = []
    
    for i, url_data in enumerate(urls, 1):
        try:
            print(f"[{i}/{len(urls)}] Analyzing: {url_data['hotel_name']}")
            print(f"    URL: {url_data['url']}")
            
            # Run the comprehensive analysis
            result = analyze_hotel_website_comprehensive(
                url_data['url'], 
                url_data['hotel_name']
            )
            
            # Add row number and other metadata
            result.update({
                'row_number': url_data.get('row_number', i),
                'hotel_name': url_data['hotel_name'],
                'url': url_data['url']
            })
            
            all_results.append(result)
            
            # Print summary for each hotel
            print("  Results:")
            print(f"    - Quicktext Script: {'[YES]' if result.get('has_quicktext_script', False) else '[NO]'}")
            print(f"    - Watermark Found: {'[YES]' if result.get('has_watermark', False) else '[NO]'}")
            print(f"    - FAQ Location: {result.get('faq_location', 'Not found')}")
            print(f"    - Title Format: {'[YES]' if result.get('title_correct_format', False) else '[NO]'}")
            print(f"    - H1 Present: {'[YES]' if result.get('has_h1', False) else '[NO]'} ({result.get('h1_count', 0)} found)")
            print(f"    - H2 Questions: {'[YES]' if result.get('has_h2_questions', False) else '[NO]'} ({result.get('faq_question_count', 0)} questions)")
            print(f"    - FAQ in Footer: {'[YES]' if result.get('faq_in_footer', False) else '[NO]'}")
            print(f"    - FAQ in URL: {'[YES]' if result.get('faq_url_contains_faq', False) else '[NO]'}")
            
            if result.get('faq_page_url'):
                print(f"    - FAQ Page: {result['faq_page_url']}")
                
            if result.get('error'):
                print(f"    - Error: {result['error']}")
                
            print()
            
            # Save results after each analysis
            pd.DataFrame(all_results).to_excel(output_file, index=False)
            
        except Exception as e:
            print(f"Error analyzing {url_data.get('hotel_name', 'Unknown')}: {str(e)}")
            continue
    
    # Final save
    if all_results:
        df = pd.DataFrame(all_results)
        df.to_excel(output_file, index=False)
        print(f"\nAnalysis complete. Results saved to: {output_file}")
        
        # Print summary
        print("\n=== SUMMARY ===")
        print(f"Total URLs analyzed: {len(all_results)}")
        print(f"Websites with FAQ script: {sum(1 for r in all_results if r.get('has_quicktext_script', False))}")
        print(f"Websites with watermark: {sum(1 for r in all_results if r.get('has_watermark', False))}")
        print(f"Websites with valid FAQ page: {sum(1 for r in all_results if r.get('faq_location') not in ['not_found', None])}")
        print(f"Websites with correct title format: {sum(1 for r in all_results if r.get('title_correct_format', False))}")
    else:
        print("No results to save.")

if __name__ == "__main__":
    analyze_marked_urls()
