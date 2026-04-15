import pandas as pd
from datetime import datetime
import sys
import os

# Import our enhanced analysis functions
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from analyze_custom_sheet_fallback import analyze_urls_from_list
except ImportError:
    print("Error: Could not import analysis functions. Make sure analyze_custom_sheet_fallback.py exists.")
    sys.exit(1)

def get_urls_from_user():
    """Get URLs from user input"""
    print("=== Q-SEO Enhanced Analysis ===")
    print("Please enter the URLs from Google Sheet column C (one per line):")
    print("Enter 'done' when finished, or press Ctrl+C to use sample data.\n")
    
    urls = []
    row_number = 1
    
    while True:
        try:
            url_input = input(f"URL {row_number}: ").strip()
            if url_input.lower() == 'done':
                break
            elif url_input:
                if url_input.startswith(('http://', 'https://')):
                    urls.append({
                        'hotel_name': f'Hotel {row_number}',
                        'url': url_input,
                        'row_number': row_number
                    })
                    row_number += 1
                else:
                    print("  Please enter a valid URL starting with http:// or https://")
        except KeyboardInterrupt:
            print("\nUsing sample data instead...")
            return get_sample_urls()
        except EOFError:
            break
    
    if not urls:
        print("No URLs entered. Using sample data...")
        return get_sample_urls()
    
    return urls

def get_sample_urls():
    """Get sample URLs for testing"""
    return [
        {'hotel_name': 'Marriott', 'url': 'https://www.marriott.com', 'row_number': 1},
        {'hotel_name': 'Hilton', 'url': 'https://www.hilton.com', 'row_number': 2},
        {'hotel_name': 'Hyatt', 'url': 'https://www.hyatt.com', 'row_number': 3},
    ]

def export_google_sheet_csv():
    """Instructions to export Google Sheet as CSV"""
    print("\n=== Alternative: Export Google Sheet as CSV ===")
    print("If you have access to the Google Sheet, you can:")
    print("1. Open the Google Sheet: https://docs.google.com/spreadsheets/d/1pRWnDxdNZ0mMYfHwICU6DwnEk5ymykY8qVgvgamp65o/edit")
    print("2. Go to File > Download > Comma-separated values (.csv)")
    print("3. Save the CSV file in this directory")
    print("4. Run this script again with: python run_analysis.py --csv your_file.csv")
    print()

def read_csv_file(filename):
    """Read URLs from CSV file"""
    try:
        df = pd.read_csv(filename)
        urls = []
        
        # Try to find the URL column (usually column C, index 2)
        url_column = None
        for i, col in enumerate(df.columns):
            if i == 2:  # Column C
                url_column = col
                break
            elif 'url' in str(col).lower():
                url_column = col
                break
        
        if url_column is None and len(df.columns) > 2:
            url_column = df.columns[2]  # Use third column if no URL column found
        
        if url_column:
            for i, row in df.iterrows():
                url = str(row[url_column]).strip()
                if url and url.startswith(('http://', 'https://')):
                    # Try to find hotel name from other columns
                    hotel_name = f'Hotel {i+1}'
                    for col in df.columns:
                        if 'hotel' in str(col).lower() or 'name' in str(col).lower():
                            if pd.notna(row[col]) and str(row[col]).strip():
                                hotel_name = str(row[col]).strip()
                                break
                    
                    urls.append({
                        'hotel_name': hotel_name,
                        'url': url,
                        'row_number': i + 1
                    })
        
        return urls
        
    except Exception as e:
        print(f"Error reading CSV file: {str(e)}")
        return []

def main():
    """Main function"""
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == '--csv' and len(sys.argv) > 2:
            csv_file = sys.argv[2]
            if os.path.exists(csv_file):
                print(f"Reading URLs from CSV file: {csv_file}")
                urls = read_csv_file(csv_file)
                if urls:
                    analyze_urls_from_list(urls)
                    return
                else:
                    print("No valid URLs found in CSV file.")
                    return
            else:
                print(f"CSV file not found: {csv_file}")
                return
        elif sys.argv[1] == '--help':
            print("Usage:")
            print("  python run_analysis.py                    # Interactive URL input")
            print("  python run_analysis.py --csv file.csv     # Read URLs from CSV file")
            print("  python run_analysis.py --help              # Show this help")
            return
    
    # Try to get URLs from user or use sample data
    urls = get_urls_from_user()
    
    if urls:
        print(f"\nStarting analysis of {len(urls)} URLs...")
        analyze_urls_from_list(urls)
    else:
        export_google_sheet_csv()

if __name__ == "__main__":
    main()
