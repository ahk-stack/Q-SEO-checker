import pandas as pd
import os
from qseo_analyzer_v4_final import analyze_hotel_website_comprehensive
from pathlib import Path
import time

def main():
    print("Starting analysis...")
    
    # Input file
    input_file = r"C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx"
    output_file = os.path.join(str(Path.home() / 'Downloads'), f"debug_analysis_{int(time.time())}.xlsx")
    
    print(f"Reading from: {input_file}")
    print(f"Will save results to: {output_file}")
    
    try:
        # Read the Excel file
        df = pd.read_excel(input_file)
        print(f"\nFound {len(df)} rows in the Excel file")
        print("Columns:", df.columns.tolist())
        
        # Check if 'URL' column exists
        if 'URL' not in df.columns:
            print("\nERROR: 'URL' column not found in the Excel file")
            print("Available columns:", df.columns.tolist())
            return
            
        # Get the first 5 URLs for testing
        urls = df['URL'].dropna().head(5).tolist()
        print(f"\nWill analyze first {len(urls)} URLs:")
        for i, url in enumerate(urls, 1):
            print(f"{i}. {url}")
        
        # Analyze each URL
        results = []
        for i, url in enumerate(urls, 1):
            print(f"\n{'='*80}")
            print(f"ANALYZING URL {i}/{len(urls)}: {url}")
            print(f"{'='*80}")
            
            try:
                # Get hotel name if available
                hotel_name = df.iloc[i-1].get('hotel_name', f'Hotel {i}')
                
                # Run the analysis
                print(f"\nStarting analysis for: {hotel_name}")
                print(f"URL: {url}")
                
                result = analyze_hotel_website_comprehensive(url, hotel_name)
                
                # Add URL and hotel name to results
                result['url'] = url
                result['hotel_name'] = hotel_name
                
                # Print results
                print("\n--- RESULTS ---")
                for key, value in result.items():
                    print(f"{key}: {value}")
                
                results.append(result)
                
                # Save after each URL
                pd.DataFrame(results).to_excel(output_file, index=False)
                print(f"\nResults saved to: {output_file}")
                
            except Exception as e:
                print(f"\nERROR analyzing {url}: {str(e)}")
                results.append({
                    'url': url,
                    'hotel_name': hotel_name if 'hotel_name' in locals() else 'Unknown',
                    'error': str(e)
                })
                
    except Exception as e:
        print(f"\nFATAL ERROR: {str(e)}")
    
    print("\nAnalysis complete!")
    print(f"Results saved to: {output_file}")

if __name__ == "__main__":
    main()
