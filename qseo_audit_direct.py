import os
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
from bs4 import BeautifulSoup
import requests
from urllib.parse import urljoin, urlparse

# Configuration
SHEET_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"  # Quicktext2025
SHEET_NAME = "M25"
DOWNLOADS_FOLDER = os.path.join(os.path.expanduser('~'), 'Downloads')
OUTPUT_FILE = os.path.join(DOWNLOADS_FOLDER, 'qseo_audit_report.xlsx')

# Headers for web requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

def get_google_sheet():
    """Authenticate and get the Google Sheet data."""
    try:
        # Use the default credentials (you'll need to set up OAuth2)
        scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/drive'
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name(
            'credentials.json', scope
        )
        client = gspread.authorize(creds)
        
        # Open the sheet
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_NAME)
        return sheet
    except Exception as e:
        print(f"Error accessing Google Sheet: {e}")
        return None

def extract_hotel_data(sheet):
    """Extract hotel data with hyperlinks."""
    try:
        # Get all values with hyperlinks
        list_of_dicts = sheet.get_all_records()
        hotels = []
        
        for row in list_of_dicts:
            # Get the cell with the hotel name and URL
            cell = sheet.find(str(row['Hotels']))  # Find the cell by value
            hotel_url = None
            
            # Try to get hyperlink
            try:
                # This is a workaround since gspread doesn't directly support hyperlinks
                # We'll use the cell's hyperlink formula if it exists
                formula = cell.formula
                if 'HYPERLINK' in formula:
                    # Extract URL from HYPERLINK formula
                    url_start = formula.find('"', formula.find('HYPERLINK')) + 1
                    url_end = formula.find('"', url_start + 1)
                    hotel_url = formula[url_start:url_end]
            except:
                pass
            
            hotels.append({
                'name': str(row['Hotels']),
                'url': hotel_url,
                'am': row.get('AM', '')
            })
        
        return hotels
    except Exception as e:
        print(f"Error extracting hotel data: {e}")
        return []

def check_website(url):
    """Check a website for Q-SEO implementation."""
    if not url or not url.startswith(('http://', 'https://')):
        return {
            'has_faq_script': False,
            'is_faq_page': False,
            'has_faq_in_footer': False,
            'has_faq_meta': False,
            'has_faq_h1': False,
            'has_faq_h2': False,
            'has_faq_footer_link': False,
            'error': 'Invalid URL'
        }
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Check for FAQ script
        has_faq_script = any('snippets.quicktext.im/static/faq-dom.min.js' in str(script) 
                            for script in soup.find_all('script', src=True))
        
        # Check if current page is a FAQ page
        is_faq_page = 'faq' in url.lower() or any('faq' in str(tag).lower() 
                                                 for tag in [soup.find('h1'), soup.title])
        
        # Check for FAQ in footer
        footer = soup.find('footer') or soup.find('div', class_='footer')
        has_faq_in_footer = False
        has_faq_footer_link = False
        
        if footer:
            has_faq_in_footer = 'faq' in footer.text.lower()
            has_faq_footer_link = any('faq' in str(a.get('href', '')).lower() 
                                     for a in footer.find_all('a', href=True))
        
        # Check FAQ page structure (if on FAQ page)
        has_faq_meta = False
        has_faq_h1 = False
        has_faq_h2 = False
        
        if is_faq_page:
            meta_desc = soup.find('meta', attrs={'name': 'description'}) or {}
            has_faq_meta = 'faq' in str(meta_desc.get('content', '')).lower()
            
            h1 = soup.find('h1')
            has_faq_h1 = h1 and 'faq' in h1.text.lower()
            
            h2s = [h2.text.lower() for h2 in soup.find_all('h2')]
            has_faq_h2 = any('faq' in h2 for h2 in h2s) or any('question' in h2 for h2 in h2s)
        
        return {
            'has_faq_script': has_faq_script,
            'is_faq_page': is_faq_page,
            'has_faq_in_footer': has_faq_in_footer,
            'has_faq_meta': has_faq_meta,
            'has_faq_h1': has_faq_h1,
            'has_faq_h2': has_faq_h2,
            'has_faq_footer_link': has_faq_footer_link,
            'error': None
        }
    except Exception as e:
        return {
            'has_faq_script': False,
            'is_faq_page': False,
            'has_faq_in_footer': False,
            'has_faq_meta': False,
            'has_faq_h1': False,
            'has_faq_h2': False,
            'has_faq_footer_link': False,
            'error': str(e)
        }

def analyze_hotels(hotels, max_hotels=None):
    """Analyze Q-SEO implementation for each hotel."""
    results = []
    
    if max_hotels:
        hotels = hotels[:max_hotels]
    
    total_hotels = len(hotels)
    for i, hotel in enumerate(hotels, 1):
        hotel_url = hotel.get('url', '')
        print(f"\nAnalyzing {i}/{total_hotels}: {hotel['name']} - {hotel_url}")
        
        result = {
            'Hotel': hotel['name'],
            'AM': hotel.get('am', ''),
            'URL': hotel_url
        }
        
        # Check the website
        check_result = check_website(hotel_url)
        
        # Add check results to the result
        result.update({
            'FAQ Script Installed': '✅' if check_result['has_faq_script'] else '❌',
            'FAQ Page Found': '✅' if check_result['is_faq_page'] else '❌',
            'FAQ in Footer': '✅' if check_result['has_faq_in_footer'] else '❌',
            'FAQ Footer Link': '✅' if check_result['has_faq_footer_link'] else '❌',
            'FAQ Meta Description': '✅' if check_result['has_faq_meta'] else '❌',
            'FAQ H1 Title': '✅' if check_result['has_faq_h1'] else '❌',
            'FAQ H2 Questions': '✅' if check_result['has_faq_h2'] else '❌',
            'Error': check_result['error'] or ''
        })
        
        results.append(result)
    
    return results

def generate_excel_report(results, filename):
    """Generate an Excel report with the analysis results."""
    if not results:
        print("No results to generate report")
        return
    
    # Create a DataFrame from the results
    df = pd.DataFrame(results)
    
    # Create a Pandas Excel writer
    writer = pd.ExcelWriter(filename, engine='openpyxl')
    df.to_excel(writer, index=False, sheet_name='Q-SEO Audit')
    
    # Get the workbook and worksheet objects
    workbook = writer.book
    worksheet = writer.sheets['Q-SEO Audit']
    
    # Set column widths
    for column in df:
        column_length = max(df[column].astype(str).map(len).max(), len(column)) + 2
        col_idx = df.columns.get_loc(column)
        worksheet.column_dimensions[chr(65 + col_idx)].width = min(column_length, 50)
    
    # Save the Excel file
    writer.close()
    print(f"\nReport saved to: {filename}")

def main():
    print("Starting Q-SEO Analyzer...")
    
    # Step 1: Get data from the Google Sheet
    print("\nFetching data from the Google Sheet...")
    sheet = get_google_sheet()
    
    if not sheet:
        print("Error: Could not access the Google Sheet")
        return
    
    # Step 2: Extract hotel data
    print("Extracting hotel information...")
    hotels = extract_hotel_data(sheet)
    
    if not hotels:
        print("No hotel data found in the sheet")
        return
    
    # Filter out hotels without URLs
    hotels_with_urls = [h for h in hotels if h.get('url')]
    print(f"Found {len(hotels_with_urls)} hotels with URLs out of {len(hotels)} total hotels")
    
    if not hotels_with_urls:
        print("No hotels with valid URLs found. Please check the data format.")
        return
    
    # Step 3: Analyze hotels (for testing, you can limit the number with max_hotels parameter)
    print("\nStarting website analysis...")
    results = analyze_hotels(hotels_with_urls, max_hotels=5)  # Remove max_hotels to analyze all
    
    # Step 4: Generate Excel report
    print("\nGenerating Excel report...")
    generate_excel_report(results, OUTPUT_FILE)
    
    print("\nAnalysis complete!")

if __name__ == "__main__":
    main()
