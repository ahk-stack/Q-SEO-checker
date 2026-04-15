import pandas as pd
import os
import sys
from qseo_analyzer_v4_final import analyze_hotel_website_comprehensive
from pathlib import Path
import logging

# Configure logging to show in console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(os.path.join(str(Path.home() / 'Downloads'), f"analysis_log_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.txt"))
    ]
)

logger = logging.getLogger(__name__)

def load_marked_urls(file_path):
    """Load URLs from the Excel file where errors were marked"""
    logger.info(f"Loading Excel file from: {file_path}")
    
    try:
        # Read the Excel file
        df = pd.read_excel(file_path)
        logger.info(f"Excel file loaded successfully. Found {len(df)} rows")
        
        # For testing, let's take the first 5 rows where there might be issues
        # In a real scenario, you'd filter for the marked rows specifically
        sample_df = df.head(5)
        logger.info(f"Processing first {len(sample_df)} rows")
        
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
                    logger.info(f"Added URL: {url} (Hotel: {hotel_name})")
                else:
                    logger.warning(f"Skipping invalid URL at row {idx+2}: {url}")
            except Exception as e:
                logger.error(f"Error processing row {idx}: {str(e)}")
        
        logger.info(f"Total valid URLs to analyze: {len(urls_to_analyze)}")
        return urls_to_analyze
    
    except Exception as e:
        logger.error(f"Error loading marked URLs: {str(e)}")
        return []

def analyze_marked_urls():
    """Analyze the URLs that were marked in the Excel file"""
    # Path to the input Excel file
    input_excel = r"C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx"
    
    # Output will be saved to Downloads folder
    downloads_path = str(Path.home() / 'Downloads')
    output_file = os.path.join(downloads_path, f"marked_urls_analysis_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
    
    logger.info("=" * 60)
    logger.info("STARTING Q-SEO ANALYSIS OF MARKED URLS")
    logger.info("=" * 60)
    
    if not os.path.exists(input_excel):
        logger.error(f"Error: File not found: {input_excel}")
        return
    
    logger.info(f"Input file: {input_excel}")
    logger.info(f"Output file: {output_file}")
    
    urls = load_marked_urls(input_excel)
    
    if not urls:
        logger.error("No valid URLs found to analyze.")
        return
    
    logger.info(f"\nFound {len(urls)} URLs to analyze. Starting analysis...\n")
    
    all_results = []
    
    for i, url_data in enumerate(urls, 1):
        logger.info(f"\n{'='*50}")
        logger.info(f"ANALYZING URL {i}/{len(urls)}")
        logger.info(f"{'='*50}")
        logger.info(f"Hotel: {url_data['hotel_name']}")
        logger.info(f"URL: {url_data['url']}")
        logger.info(f"Row Number: {url_data.get('row_number', i)}")
        
        try:
            # Run the comprehensive analysis
            logger.info("Starting comprehensive analysis...")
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
            
            # Print detailed results
            logger.info("\n--- ANALYSIS RESULTS ---")
            logger.info(f"Quicktext Script Detected: {'YES' if result.get('has_quicktext_script', False) else 'NO'}")
            logger.info(f"Watermark Found: {'YES' if result.get('has_watermark', False) else 'NO'}")
            logger.info(f"FAQ Location: {result.get('faq_location', 'Not found')}")
            logger.info(f"Title Format Correct: {'YES' if result.get('title_correct_format', False) else 'NO'}")
            logger.info(f"H1 Present: {'YES' if result.get('has_h1', False) else 'NO'} (Count: {result.get('h1_count', 0)})")
            logger.info(f"H2 Questions: {'YES' if result.get('has_h2_questions', False) else 'NO'} (Count: {result.get('faq_question_count', 0)})")
            logger.info(f"FAQ in Footer: {'YES' if result.get('faq_in_footer', False) else 'NO'}")
            logger.info(f"FAQ in URL: {'YES' if result.get('faq_url_contains_faq', False) else 'NO'}")
            
            if result.get('faq_page_url'):
                logger.info(f"FAQ Page URL: {result['faq_page_url']}")
                
            if result.get('error'):
                logger.error(f"Analysis Error: {result['error']}")
            else:
                logger.info("Analysis completed successfully")
            
            # Save results after each analysis
            try:
                pd.DataFrame(all_results).to_excel(output_file, index=False)
                logger.info(f"Results saved to: {output_file}")
            except Exception as e:
                logger.error(f"Error saving results: {str(e)}")
                
        except Exception as e:
            logger.error(f"Error analyzing {url_data.get('hotel_name', 'Unknown')}: {str(e)}")
            continue
    
    # Final save and summary
    logger.info("\n" + "="*60)
    logger.info("ANALYSIS COMPLETE")
    logger.info("="*60)
    
    if all_results:
        try:
            df = pd.DataFrame(all_results)
            df.to_excel(output_file, index=False)
            logger.info(f"Final results saved to: {output_file}")
            
            # Print summary
            logger.info("\n--- SUMMARY ---")
            logger.info(f"Total URLs analyzed: {len(all_results)}")
            logger.info(f"Websites with FAQ script: {sum(1 for r in all_results if r.get('has_quicktext_script', False))}")
            logger.info(f"Websites with watermark: {sum(1 for r in all_results if r.get('has_watermark', False))}")
            logger.info(f"Websites with valid FAQ page: {sum(1 for r in all_results if r.get('faq_location') not in ['not_found', None])}")
            logger.info(f"Websites with correct title format: {sum(1 for r in all_results if r.get('title_correct_format', False))}")
            
            # Detailed breakdown
            logger.info("\n--- DETAILED BREAKDOWN ---")
            for idx, result in enumerate(all_results, 1):
                logger.info(f"\n{idx}. {result.get('hotel_name', 'Unknown')}")
                logger.info(f"   URL: {result.get('url', 'N/A')}")
                logger.info(f"   Script: {'YES' if result.get('has_quicktext_script', False) else 'NO'}")
                logger.info(f"   Watermark: {'YES' if result.get('has_watermark', False) else 'NO'}")
                logger.info(f"   FAQ: {result.get('faq_location', 'Not found')}")
                logger.info(f"   Title: {'YES' if result.get('title_correct_format', False) else 'NO'}")
                logger.info(f"   H1: {'YES' if result.get('has_h1', False) else 'NO'}")
                logger.info(f"   H2: {'YES' if result.get('has_h2_questions', False) else 'NO'}")
                logger.info(f"   Footer FAQ: {'YES' if result.get('faq_in_footer', False) else 'NO'}")
                
        except Exception as e:
            logger.error(f"Error saving final results: {str(e)}")
    else:
        logger.warning("No results to save.")

if __name__ == "__main__":
    analyze_marked_urls()
