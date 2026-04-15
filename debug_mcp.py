import requests
import json
from pprint import pprint

MCP_SERVER_URL = "http://localhost:3000"
QUICKTEXT2025_FILE_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"

def fetch_m25_data():
    """Fetch and analyze data from M25 sheet"""
    try:
        print(f"Fetching data from MCP server: {MCP_SERVER_URL}")
        url = f"{MCP_SERVER_URL}/sheets/{QUICKTEXT2025_FILE_ID}/read"
        params = {
            'sheetName': 'M25',
            'dataRange': 'A1:Z10'  # First 10 rows for debugging
        }
        
        print(f"\nRequest URL: {url}")
        print(f"Request params: {params}")
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json().get('data', [])
        print(f"\nSuccessfully fetched {len(data)} rows from M25 sheet")
        
        if not data:
            print("No data returned from the server")
            return
            
        # Print column headers
        print("\nColumn Headers:")
        print("---------------")
        headers = list(data[0].keys())
        print(headers)
        
        # Print first few rows of data
        print("\nFirst 3 Rows:")
        print("-------------")
        for i, row in enumerate(data[:3], 1):
            print(f"\nRow {i}:")
            for key, value in row.items():
                if key.endswith('_bgColor'):
                    continue  # Skip background colors for cleaner output
                print(f"  {key}: {value}")
                
        # Check for FAQ column
        print("\nChecking for FAQ column...")
        faq_values = set()
        for row in data:
            if 'FAQ' in row:
                faq_values.add(str(row['FAQ']).strip().upper())
        print(f"Unique FAQ values: {faq_values}")
        
        # Look for Q-SEO entries
        qseo_rows = [row for row in data if str(row.get('FAQ', '')).strip().upper() == 'Q-SEO']
        print(f"\nFound {len(qseo_rows)} rows with FAQ='Q-SEO'")
        
        if qseo_rows:
            print("\nFirst Q-SEO row found:")
            for key, value in qseo_rows[0].items():
                if key.endswith('_bgColor'):
                    continue
                print(f"  {key}: {value}")
                
    except requests.exceptions.RequestException as e:
        print(f"\nError fetching M25 data: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response status: {e.response.status_code}")
            print(f"Response text: {e.response.text[:500]}")
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")

if __name__ == "__main__":
    fetch_m25_data()
