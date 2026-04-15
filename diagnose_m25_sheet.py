import requests
import json
from pprint import pprint

# MCP Server Configuration
MCP_SERVER_URL = "http://localhost:3000"
QUICKTEXT2025_FILE_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"

def fetch_sheet_data(sheet_name, range_name):
    """Fetch data from specified sheet and range"""
    try:
        url = f"{MCP_SERVER_URL}/sheets/{QUICKTEXT2025_FILE_ID}/read?sheetName={sheet_name}&dataRange={range_name}"
        print(f"Fetching data from: {url}")
        response = requests.get(url)
        response.raise_for_status()
        
        data = response.json()
        if data.get('success'):
            return data.get('data', [])
        else:
            print("Error fetching data from MCP server:", data.get('error'))
            return None
    except Exception as e:
        print(f"Error connecting to MCP server: {str(e)}")
        return None

def analyze_sheet_structure(data):
    """Analyze the structure of the sheet data"""
    if not data:
        print("No data to analyze")
        return
    
    print("\n=== SHEET STRUCTURE ===")
    print(f"Total rows: {len(data)}")
    
    if len(data) > 0:
        print("\nFirst row (header):")
        pprint(data[0])
        
        print("\nAvailable columns:")
        if isinstance(data[0], dict):
            for i, key in enumerate(data[0].keys(), 1):
                print(f"{i}. {key}")
        
        if len(data) > 1:
            print("\nFirst data row:")
            pprint(data[1] if len(data) > 1 else "No data rows found")
    
    # Check for FAQ column and count Q-SEO values
    if len(data) > 1 and isinstance(data[0], dict):
        faq_column = None
        for col in data[0].keys():
            if 'faq' in col.lower():
                faq_column = col
                break
        
        if faq_column:
            print(f"\nFound FAQ column: {faq_column}")
            qseo_count = sum(1 for row in data[1:] if isinstance(row, dict) and 
                           row.get(faq_column, '').strip().upper() == 'Q-SEO')
            print(f"Number of Q-SEO entries: {qseo_count}")
            
            # Print sample Q-SEO entries
            print("\nSample Q-SEO entries:")
            count = 0
            for row in data[1:]:
                if isinstance(row, dict) and row.get(faq_column, '').strip().upper() == 'Q-SEO':
                    print(f"- {row.get('Hotels', 'N/A')} (AM: {row.get('AM', 'N/A')})")
                    count += 1
                    if count >= 3:  # Show max 3 samples
                        break
            if count == 0:
                print("No Q-SEO entries found")
        else:
            print("\nNo FAQ column found in the sheet")
            
            # Print all column names that might be related to FAQ
            print("\nColumns that might be related to FAQ:")
            faq_related = [col for col in data[0].keys() if 'faq' in col.lower() or 'question' in col.lower()]
            if faq_related:
                for col in faq_related:
                    print(f"- {col}")
            else:
                print("No FAQ-related columns found")

def main():
    print("=== M25 Sheet Diagnostic Tool ===\n")
    
    # First, check if we can access the sheet
    print("Testing connection to M25 sheet...")
    test_data = fetch_sheet_data("M25", "A1:Z10")  # Get first 10 rows for testing
    
    if test_data:
        print("\n[SUCCESS] Successfully connected to M25 sheet")
        analyze_sheet_structure(test_data)
        
        # If we found Q-SEO entries in the first 10 rows, fetch more data
        if len(test_data) > 1 and any('faq' in str(k).lower() for k in test_data[0].keys()):
            print("\nFetching more data to analyze Q-SEO distribution...")
            more_data = fetch_sheet_data("M25", "A1:Z100")  # Get first 100 rows
            if more_data:
                analyze_sheet_structure(more_data)
    else:
        print("\n✗ Failed to fetch data from M25 sheet")
        
        # Try to list available sheets
        print("\nAttempting to list available sheets...")
        sheets_url = f"{MCP_SERVER_URL}/sheets/{QUICKTEXT2025_FILE_ID}/sheets"
        try:
            response = requests.get(sheets_url)
            if response.status_code == 200:
                sheets = response.json()
                if sheets.get('success') and 'sheets' in sheets:
                    print("\nAvailable sheets:")
                    for i, sheet in enumerate(sheets['sheets'], 1):
                        print(f"{i}. {sheet['name']} (ID: {sheet['sheetId']})")
                else:
                    print("Could not retrieve sheet list:", sheets.get('error', 'Unknown error'))
            else:
                print(f"Error fetching sheet list: {response.status_code}")
        except Exception as e:
            print(f"Error listing sheets: {str(e)}")

if __name__ == "__main__":
    main()
