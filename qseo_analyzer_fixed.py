import asyncio
from playwright.async_api import async_playwright
import pandas as pd
import requests
import json
from urllib.parse import urljoin, urlparse, quote_plus
import time
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('qseo_analysis.log')
    ]
)
logger = logging.getLogger(__name__)

# MCP Server Configuration
MCP_SERVER_URL = "http://localhost:3000"
QUICKTEXT2025_FILE_ID = "1WnR75qKxYmWsQjFg38npINi-QtOamoktwTHuksw6ZQQ"

# Quicktext configuration
QUICKTEXT_SCRIPT_URL = "https://snippets.quicktext.im/static/faq-dom.min.js"
WATERMARK_TEXT = "Dynamic FAQ for hotels powered by Quicktext"

def is_valid_url(url):
    """Check if a URL is valid"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False

def fetch_m25_data():
    """Fetch data from M25 sheet using MCP server with detailed logging"""
    try:
        logger.info(f"Fetching data from MCP server: {MCP_SERVER_URL}")
        url = f"{MCP_SERVER_URL}/sheets/{QUICKTEXT2025_FILE_ID}/read"
        params = {
            'sheetName': 'M25',
            'dataRange': 'A1:Z5000',
            'includeHyperlinks': 'true'  # Make sure to include hyperlinks
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json().get('data', [])
        logger.info(f"Successfully fetched {len(data)} rows from M25 sheet")
        return data
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching M25 data: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response text: {e.response.text[:500]}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error in fetch_m25_data: {str(e)}", exc_info=True)
        return []

def extract_qseo_hotels(data):
    """Extract hotels with Q-SEO status and their URLs from hyperlinks"""
    qseo_hotels = []
    logger.info("Starting extraction of Q-SEO hotels...")
    
    for i, row in enumerate(data, 1):
        try:
            # Check if FAQ status is Q-SEO (case-insensitive)
            faq_status = str(row.get('FAQ', '')).strip().upper()
            if faq_status != 'Q-SEO':
                continue
                
            hotel_name = str(row.get('Hotels', '')).strip()
            if not hotel_name:
                logger.warning(f"Skipping row {i}: Empty hotel name")
                continue
                
            am_name = str(row.get('AM', '')).strip()
            
            # Get URL from hyperlink in the Hotels column
            hotel_url = row.get('Hotels_hyperlink', '')
            
            if not hotel_url:
                logger.warning(f"No hyperlink found for hotel: {hotel_name}")
                continue
                
            # Clean up the URL if needed
            hotel_url = str(hotel_url).strip()
            if not hotel_url.startswith(('http://', 'https://')):
                hotel_url = f'https://{hotel_url}'
                
            if not is_valid_url(hotel_url):
                logger.warning(f"Invalid URL for {hotel_name}: {hotel_url}")
                continue
            
            qseo_hotels.append({
                'hotel_name': hotel_name,
                'am_name': am_name,
                'url': hotel_url,
                'faq_status': 'Q-SEO',
                'row_number': i
            })
            logger.info(f"Added hotel: {hotel_name} - {hotel_url}")
                
        except Exception as e:
            logger.error(f"Error processing row {i}: {str(e)}", exc_info=True)
            continue
    
    logger.info(f"Extracted {len(qseo_hotels)} Q-SEO hotels with valid URLs")
    return qseo_hotels

async def analyze_website_with_playwright(url, hotel_name):
    """Analyze a website for Q-SEO implementation using Playwright"""
    results = {
        'hotel_name': hotel_name,
        'url': url,
        'quicktext_script_found': False,
        'watermark_found': False,
        'faq_page_found': False,
        'faq_page_url': '',
        'analysis_notes': [],
        'analysis_timestamp': datetime.now().isoformat()
    }
    
    if not url or not is_valid_url(url):
        results['analysis_notes'].append("Invalid or missing URL")
        return results
    
    try:
        async with async_playwright() as p:
            # Launch browser
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # Navigate to homepage
                await page.goto(url, timeout=30000)
                
                # Check for Quicktext script
                content = await page.content()
                results['quicktext_script_found'] = QUICKTEXT_SCRIPT_URL in content
                results['watermark_found'] = WATERMARK_TEXT in content
                
                # Look for FAQ page
                faq_links = await page.query_selector_all("a[href*='faq'], a:has-text('FAQ'), a:has-text('Faq')")
                
                if faq_links:
                    # Try to find the most likely FAQ link
                    faq_href = None
                    for link in faq_links:
                        href = await link.get_attribute('href')
                        if href:
                            # Make relative URLs absolute
                            if href.startswith('/'):
                                parsed_url = urlparse(url)
                                href = f"{parsed_url.scheme}://{parsed_url.netloc}{href}"
                            elif not href.startswith(('http://', 'https://')):
                                href = f"{url.rstrip('/')}/{href.lstrip('/')}"
                            
                            if is_valid_url(href):
                                faq_href = href
                                break
                    
                    if faq_href:
                        results['faq_page_url'] = faq_href
                        results['faq_page_found'] = True
                        
                        # Analyze FAQ page
                        try:
                            await page.goto(faq_href, timeout=30000)
                            faq_content = await page.content()
                            
                            # Check for FAQ elements
                            title = await page.title()
                            h1 = await page.query_selector('h1')
                            h1_text = await h1.inner_text() if h1 else ""
                            
                            results['faq_title'] = title
                            results['has_h1'] = bool(h1_text)
                            results['h1_text'] = h1_text[:100] + ('...' if len(h1_text) > 100 else '')
                            
                            # Check for structured data
                            ld_json = await page.query_selector_all('script[type="application/ld+json"]')
                            results['has_structured_data'] = len(ld_json) > 0
                            
                        except Exception as e:
                            results['analysis_notes'].append(f"Error analyzing FAQ page: {str(e)}")
                
            except Exception as e:
                results['analysis_notes'].append(f"Error during analysis: {str(e)}")
            
            finally:
                await browser.close()
    
    except Exception as e:
        results['analysis_notes'].append(f"Playwright error: {str(e)}")
    
    return results

async def analyze_hotels(hotels):
    """Analyze multiple hotels asynchronously"""
    tasks = []
    for hotel in hotels:
        task = asyncio.create_task(
            analyze_website_with_playwright(hotel['url'], hotel['hotel_name'])
        )
        tasks.append(task)
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter out any exceptions
    valid_results = []
    for result in results:
        if isinstance(result, Exception):
            logger.error(f"Error in analysis task: {str(result)}")
        else:
            valid_results.append(result)
    
    return valid_results

def generate_excel_report(results, output_file=None):
    """Generate an Excel report from the analysis results"""
    if not output_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"qseo_analysis_{timestamp}.xlsx"
    
    # Convert results to DataFrame
    df = pd.DataFrame(results)
    
    # Reorder columns for better readability
    columns = [
        'hotel_name', 'am_name', 'url', 'quicktext_script_found', 
        'watermark_found', 'faq_page_found', 'faq_page_url',
        'faq_title', 'has_h1', 'h1_text', 'has_structured_data',
        'analysis_notes', 'analysis_timestamp'
    ]
    
    # Only include columns that exist in the DataFrame
    columns = [col for col in columns if col in df.columns]
    df = df[columns]
    
    # Save to Excel
    df.to_excel(output_file, index=False, engine='openpyxl')
    logger.info(f"Report saved to {output_file}")
    return output_file

async def main():
    """Main function to run the Q-SEO analysis"""
    logger.info("Starting Q-SEO analysis...")
    
    # Step 1: Fetch data from M25 sheet
    logger.info("Fetching data from M25 sheet...")
    sheet_data = fetch_m25_data()
    
    if not sheet_data:
        logger.error("No data received from M25 sheet")
        return
    
    # Step 2: Extract Q-SEO hotels with hyperlinks
    logger.info("Processing Q-SEO hotels...")
    qseo_hotels = extract_qseo_hotels(sheet_data)
    
    if not qseo_hotels:
        logger.warning("No Q-SEO hotels found with valid hyperlinks.")
        return
    
    logger.info(f"Found {len(qseo_hotels)} Q-SEO hotels with valid URLs")
    
    # Step 3: Analyze websites
    logger.info("Starting website analysis...")
    results = await analyze_hotels(qseo_hotels)
    
    # Step 4: Generate report
    if results:
        report_file = generate_excel_report(results)
        logger.info(f"Analysis complete. Report saved to: {report_file}")
    else:
        logger.warning("No results to report")

if __name__ == "__main__":
    asyncio.run(main())
