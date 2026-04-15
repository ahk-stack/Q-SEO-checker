import os
import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin, urlparse
import openpyxl
from openpyxl.styles import PatternFill, Font
from openpyxl.utils import get_column_letter
from playwright.sync_api import sync_playwright

# Get the user's Downloads folder path
DOWNLOADS_FOLDER = os.path.join(os.path.expanduser('~'), 'Downloads')

# Configuration
SHEET_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"  # Quicktext2025
SHEET_NAME = "M25"
API_BASE_URL = "http://localhost:3000"
OUTPUT_FILE = "qseo_audit_report.xlsx"

# Headers for web requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def get_sheet_data():
    """Fetch data from the M25 sheet."""
    try:
        url = f"{API_BASE_URL}/sheets/{SHEET_ID}/read?sheetName={SHEET_NAME}"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching sheet data: {e}")
        return None

def extract_hotel_data(data):
    """Extract hotel data from the sheet with hyperlinks and Q-SEO filter."""
    hotels = []
    
    for item in data.get('data', []):
        faq_status = item.get('FAQ', '')  # Get FAQ column value
        if faq_status == 'Q-SEO':  # Only process hotels with Q-SEO status
            hotel_name = item.get('Hotels', '')
            am = item.get('AM', '')
            hotel_url = item.get('Hotels_hyperlink', '')  # Extract hyperlink
            
            hotels.append({
                'name': hotel_name,
                'url': hotel_url,
                'am': am,
                'faq_status': faq_status
            })
    
    return hotels

def check_website(url):
    """Check a website for Q-SEO implementation."""
    if not url:
        return {
            'error': 'No URL provided',
            'has_faq_script': False,
            'has_faq_in_footer': False,
            'faq_url': None,
            'has_faq_meta': False,
            'has_h1_title': False,
            'has_h2_questions': False,
            'is_faq_page': False,
            'footer_has_faq_link': False
        }
    
    try:
        # Ensure URL has a scheme
        if not url.startswith(('http://', 'https://')):
            url = f'https://{url}'
        
        # Fetch the homepage
        try:
            response = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
            response.raise_for_status()
            final_url = response.url  # Get final URL after redirects
            soup = BeautifulSoup(response.text, 'html.parser')
        except Exception as e:
            return {
                'error': f'Error fetching {url}: {str(e)}',
                'has_faq_script': False,
                'has_faq_in_footer': False,
                'faq_url': None,
                'has_faq_meta': False,
                'has_h1_title': False,
                'has_h2_questions': False,
                'is_faq_page': False,
                'footer_has_faq_link': False
            }
        
        # Check for Quicktext FAQ script
        has_faq_script = bool(soup.find('script', {'src': 'https://snippets.quicktext.im/static/faq-dom.min.js'}))
        
        # Check for FAQ in footer
        footer = soup.find('footer')
        has_faq_in_footer = False
        faq_links = []
        
        if footer:
            for a in footer.find_all('a', href=True):
                if 'faq' in a.get('href', '').lower():
                    has_faq_in_footer = True
                    faq_links.append(a['href'])
        
        # Check for FAQ page in navigation
        nav_links = soup.find_all(['nav', 'header', 'div'], class_=lambda x: x and 'nav' in x.lower())
        for nav in nav_links:
            for a in nav.find_all('a', href=True):
                if 'faq' in a.get('href', '').lower():
                    faq_links.append(a['href'])
        
        # Process FAQ links
        faq_url = None
        has_faq_meta = False
        has_h1_title = False
        has_h2_questions = False
        is_faq_page = False
        
        # Check if current page is FAQ page
        if 'faq' in final_url.lower() or any('faq' in tag.get_text().lower() 
                                           for tag in soup.find_all(['h1', 'h2', 'title']) 
                                           if tag.get_text()):
            is_faq_page = True
            faq_url = final_url
            
            # Check for FAQ meta
            meta_desc = soup.find('meta', {'name': 'description'})
            if meta_desc and 'faq' in meta_desc.get('content', '').lower():
                has_faq_meta = True
            
            # Check for H1 title
            h1 = soup.find('h1')
            if h1 and 'faq' in h1.get_text().lower():
                has_h1_title = True
            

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
        check_result = check_website(hotel['url'])
        
        # Add check results to the result
        result.update({
            'FAQ Script Installed': '✅' if check_result['has_faq_script'] else '❌',
            'FAQ Page Found': '✅' if check_result['is_faq_page'] else '❌',
            'FAQ in Footer': '✅' if check_result['has_faq_in_footer'] else '❌',
            'FAQ URL': check_result['faq_url'] or 'Not found',
            'Has FAQ Meta': '✅' if check_result['has_faq_meta'] else '❌',
            'Has H1 Title': '✅' if check_result['has_h1_title'] else '❌',
            'Has H2 Questions': '✅' if check_result['has_h2_questions'] else '❌',
            'Footer Has FAQ Link': '✅' if check_result['footer_has_faq_link'] else '❌'
        })
        
        # Add error if any
        if check_result['error']:
            result['Error'] = check_result['error']
        
        results.append(result)
        
        # Add a small delay to avoid overwhelming the server
        time.sleep(2)
    
    return results

def generate_excel_report(results, filename):
    """Generate an Excel report with the analysis results."""
    if not results:
        print("No results to generate report")
        return
    
    # Create a DataFrame
    df = pd.DataFrame(results)
    
    # Reorder columns
    columns = ['Hotel', 'AM', 'URL', 'FAQ Script Installed', 'FAQ Page Found', 
               'FAQ in Footer', 'FAQ URL', 'Has FAQ Meta', 'Has H1 Title', 
               'Has H2 Questions', 'Footer Has FAQ Link']
    
    if 'Error' in df.columns:
        columns.append('Error')
    
    df = df[columns]
    
    # Create Excel writer
    writer = pd.ExcelWriter(filename, engine='openpyxl')
    df.to_excel(writer, index=False, sheet_name='Q-SEO Audit')
    
    # Get workbook and worksheet
    workbook = writer.book
    worksheet = writer.sheets['Q-SEO Audit']
    
    # Set column widths
    for column in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        
        # Find the maximum length of content in the column
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        
        # Set column width with some padding
        adjusted_width = (max_length + 2) * 1.2
        worksheet.column_dimensions[column_letter].width = min(adjusted_width, 50)
    
    # Apply conditional formatting
    red_fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
    green_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
    
    for row in worksheet.iter_rows(min_row=2, max_row=len(df)+1, min_col=4, max_col=11):
        for cell in row:
            if cell.value == '✅':
                cell.fill = green_fill
            elif cell.value == '❌':
                cell.fill = red_fill
    
    # Save the workbook
    workbook.save(filename)
    print(f"\nReport generated: {filename}")

def main():
    print("Starting Q-SEO Analyzer...")
    
    # Step 1: Get data from the M25 sheet
    print("\nFetching data from the M25 sheet...")
    sheet_data = get_sheet_data()
    
    if not sheet_data or 'data' not in sheet_data:
        print("Error: Could not fetch data from the M25 sheet")
        return
    
    # Step 2: Extract hotel data
    print("Extracting hotel information...")
    hotels = extract_hotel_data(sheet_data)
    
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
    
    # Step 4: Generate Excel report in Downloads folder
    output_path = os.path.join(DOWNLOADS_FOLDER, 'qseo_audit_report.xlsx')
    print(f"\nGenerating Excel report at: {output_path}")
    generate_excel_report(results, output_path)
    
    print("\nAnalysis complete!")
    print(f"Report saved to: {output_path}")

if __name__ == "__main__":
    main()
