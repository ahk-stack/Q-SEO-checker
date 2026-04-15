import pandas as pd
import requests
from datetime import datetime
import sys
import os

# Import our enhanced analysis functions
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from analyze_custom_sheet_fallback import analyze_urls_from_list
except ImportError:
    print("Error: Could not import analysis functions.")
    sys.exit(1)

def get_sheet_data_via_export():
    """Get Google Sheet data via CSV export"""
    sheet_id = "1pRWnDxdNZ0mMYfHwICU6DwnEk5ymykY8qVgvgamp65o"
    gid = "1103093326"
    
    # Google Sheets CSV export URL
    csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    
    try:
        print(f"Attempting to fetch Google Sheet data...")
        response = requests.get(csv_url, timeout=30)
        response.raise_for_status()
        
        # Parse CSV data
        from io import StringIO
        csv_data = StringIO(response.text)
        df = pd.read_csv(csv_data)
        
        print(f"Successfully fetched {len(df)} rows from Google Sheet")
        return df
        
    except Exception as e:
        print(f"Error fetching Google Sheet: {str(e)}")
        return None

def extract_urls_from_dataframe(df):
    """Extract URLs from column C (index 2) of dataframe"""
    urls_to_analyze = []
    
    if df is None or len(df) == 0:
        print("No data found in sheet")
        return []
    
    print(f"Processing {len(df)} rows from Google Sheet...")
    
    for i, row in df.iterrows():
        try:
            # Get URL from column C (index 2)
            url = None
            if len(row) > 2:  # Check if column C exists
                url_cell = row.iloc[2]  # Third column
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
                # Extract hotel name from other columns for better reporting
                hotel_name = f"Hotel {i+1}"  # Default
                for col_name, value in row.items():
                    if any(term in str(col_name).lower() for term in ['hotel', 'name', 'property']):
                        if pd.notna(value) and str(value).strip():
                            hotel_name = str(value).strip()
                            break
                
                urls_to_analyze.append({
                    'hotel_name': hotel_name,
                    'url': url,
                    'row_number': i + 1
                })
                print(f"Found URL: {hotel_name} - {url}")
            elif url:
                print(f"Skipping invalid URL in row {i+1}: {url}")
                
        except Exception as e:
            print(f"Error processing row {i+1}: {str(e)}")
            continue
    
    print(f"\nFound {len(urls_to_analyze)} valid URLs to analyze")
    return urls_to_analyze

def main():
    """Main function to analyze Google Sheet URLs"""
    print("=== Q-SEO Google Sheet Analysis ===")
    print("Sheet ID: 1pRWnDxdNZ0mMYfHwICU6DwnEk5ymykY8qVgvgamp65o")
    print("GID: 1103093326 (Column C)")
    print()
    
    # Get sheet data
    df = get_sheet_data_via_export()
    if df is None:
        print("Failed to fetch Google Sheet data.")
        print("Please ensure the sheet is publicly accessible or check the sheet ID.")
        return
    
    # Extract URLs from column C
    urls = extract_urls_from_dataframe(df)
    if not urls:
        print("No valid URLs found in column C")
        return
    
    # Run analysis
    analyze_urls_from_list(urls)

if __name__ == "__main__":
    main()
