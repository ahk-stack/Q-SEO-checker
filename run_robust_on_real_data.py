import pandas as pd
import requests
from datetime import datetime
import sys
import os

# Import robust analyzer
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from qseo_analyzer_v3_robust import analyze_urls_robust
except ImportError:
    print("Error: Could not import robust analyzer.")
    sys.exit(1)

def get_sheet_data_for_testing():
    """Get a few sample URLs from Google Sheet for testing"""
    sheet_id = "1pRWnDxdNZ0mMYfHwICU6DwnEk5ymykY8qVgvgamp65o"
    gid = "1103093326"
    
    # Google Sheets CSV export URL - limit to first 20 rows for testing
    csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    
    try:
        print(f"Fetching sample data from Google Sheet...")
        response = requests.get(csv_url, timeout=30)
        response.raise_for_status()
        
        # Parse CSV data
        from io import StringIO
        csv_data = StringIO(response.text)
        df = pd.read_csv(csv_data)
        
        # Take first 10 rows for testing
        sample_df = df.head(10)
        print(f"Successfully fetched {len(sample_df)} sample rows from Google Sheet")
        return sample_df
        
    except Exception as e:
        print(f"Error fetching Google Sheet: {str(e)}")
        return None

def extract_test_urls(df):
    """Extract URLs from sample dataframe"""
    test_urls = []
    
    if df is None or len(df) == 0:
        return []
    
    for i, row in df.iterrows():
        try:
            # Get URL from column C (index 2)
            url = None
            if len(row) > 2:
                url_cell = row.iloc[2]
                if pd.notna(url_cell):
                    url = str(url_cell).strip()
            
            # Also try to find by column names
            if not url or not url.startswith('http'):
                for col_name, value in row.items():
                    if 'url' in str(col_name).lower() or 'website' in str(col_name).lower():
                        if pd.notna(value) and str(value).strip():
                            url = str(value).strip()
                            break
            
            # Clean and validate URL
            if url and url.lower().startswith('http'):
                # Extract hotel name
                hotel_name = f"Hotel {i+1}"
                for col_name, value in row.items():
                    if any(term in str(col_name).lower() for term in ['hotel', 'name', 'property']):
                        if pd.notna(value) and str(value).strip():
                            hotel_name = str(value).strip()
                            break
                
                test_urls.append({
                    'hotel_name': hotel_name,
                    'url': url,
                    'row_number': i + 1
                })
                print(f"Test URL {len(test_urls)}: {hotel_name} - {url}")
                
                # Stop after 5 URLs for testing
                if len(test_urls) >= 5:
                    break
                    
        except Exception as e:
            print(f"Error processing row {i+1}: {str(e)}")
            continue
    
    return test_urls

def main():
    """Main function to test robust analyzer on real data"""
    print("=== Testing Robust Analyzer on Real Google Sheet Data ===")
    print("This will test the enhanced detection on actual hotel websites")
    print()
    
    # Get sample data
    df = get_sheet_data_for_testing()
    if df is None:
        print("Failed to fetch Google Sheet data for testing.")
        return
    
    # Extract test URLs
    test_urls = extract_test_urls(df)
    if not test_urls:
        print("No valid URLs found for testing")
        return
    
    print(f"\nTesting robust analyzer on {len(test_urls)} real hotel URLs...")
    print("This will validate the fixes for:")
    print("- FAQ script detection")
    print("- FAQ URL validation") 
    print("- Heading tag analysis")
    print("- Title format validation")
    print("- Footer FAQ detection")
    print()
    
    # Run robust analysis
    results = analyze_urls_robust(test_urls)
    
    if results:
        print(f"\n=== Test Validation Results ===")
        print(f"Analyzed {len(results)} real hotel URLs")
        
        # Summary of detection improvements
        script_detected = sum(1 for r in results if r.get('has_quicktext_script', False))
        watermark_detected = sum(1 for r in results if r.get('has_watermark', False))
        faq_found = sum(1 for r in results if r.get('faq_location') not in ['not_found', None])
        h1_found = sum(1 for r in results if r.get('has_h1', False))
        h2_questions_found = sum(1 for r in results if r.get('has_h2_questions', False))
        title_correct = sum(1 for r in results if r.get('title_correct_format', False))
        footer_faq_found = sum(1 for r in results if r.get('faq_in_footer', False))
        errors = sum(1 for r in results if r.get('error'))
        
        print(f"FAQ Script Detected: {script_detected}/{len(results)}")
        print(f"Watermark Detected: {watermark_detected}/{len(results)}")
        print(f"FAQ Content Found: {faq_found}/{len(results)}")
        print(f"H1 Present: {h1_found}/{len(results)}")
        print(f"H2 Questions: {h2_questions_found}/{len(results)}")
        print(f"Title Format Correct: {title_correct}/{len(results)}")
        print(f"Footer FAQ: {footer_faq_found}/{len(results)}")
        print(f"Errors: {errors}/{len(results)}")
        
        print(f"\nRobust analyzer validation complete!")
        print("Compare these results with your marked examples in Excel file.")
        print("If issues persist, we can further refine the detection logic.")
        
        return results
    else:
        print("No results generated from robust analysis")
        return []

if __name__ == "__main__":
    main()
