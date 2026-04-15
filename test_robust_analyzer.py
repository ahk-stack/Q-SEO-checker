import pandas as pd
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

def test_robust_analyzer():
    """Test robust analyzer with sample problematic URLs"""
    print("=== Testing Robust Q-SEO Analyzer ===")
    print("Testing enhanced detection on sample URLs...\n")
    
    # Sample test URLs - replace with actual problematic ones from your Excel file
    test_urls = [
        {
            'hotel_name': 'Test Hotel - FAQ Script Issue', 
            'url': 'https://example-hotel-with-faq-script.com', 
            'row_number': 1
        },
        {
            'hotel_name': 'Test Hotel - Invalid FAQ URL', 
            'url': 'https://example-hotel-invalid-faq.com', 
            'row_number': 2
        },
        {
            'hotel_name': 'Test Hotel - Heading Issue', 
            'url': 'https://example-hotel-heading.com', 
            'row_number': 3
        },
        {
            'hotel_name': 'Test Hotel - Title Format Issue', 
            'url': 'https://example-hotel-title.com', 
            'row_number': 4
        },
        {
            'hotel_name': 'Test Hotel - Footer FAQ Issue', 
            'url': 'https://example-hotel-footer.com', 
            'row_number': 5
        }
    ]
    
    print("Test URLs:")
    for url_data in test_urls:
        print(f"  {url_data['hotel_name']}: {url_data['url']}")
    print()
    
    print("Running robust analysis...")
    results = analyze_urls_robust(test_urls)
    
    if results:
        print(f"\n=== Test Results ===")
        print(f"Analyzed {len(results)} test URLs")
        
        # Summary of improvements
        script_detected = sum(1 for r in results if r.get('has_quicktext_script', False))
        watermark_detected = sum(1 for r in results if r.get('has_watermark', False))
        faq_found = sum(1 for r in results if r.get('faq_location') not in ['not_found', None])
        h1_found = sum(1 for r in results if r.get('has_h1', False))
        h2_questions_found = sum(1 for r in results if r.get('has_h2_questions', False))
        title_correct = sum(1 for r in results if r.get('title_correct_format', False))
        footer_faq_found = sum(1 for r in results if r.get('faq_in_footer', False))
        
        print(f"FAQ Script Detected: {script_detected}/{len(results)}")
        print(f"Watermark Detected: {watermark_detected}/{len(results)}")
        print(f"FAQ Content Found: {faq_found}/{len(results)}")
        print(f"H1 Present: {h1_found}/{len(results)}")
        print(f"H2 Questions: {h2_questions_found}/{len(results)}")
        print(f"Title Format Correct: {title_correct}/{len(results)}")
        print(f"Footer FAQ: {footer_faq_found}/{len(results)}")
        
        print(f"\nResults saved to: qseo_robust_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
        
        return results
    else:
        print("No results generated")
        return []

if __name__ == "__main__":
    test_robust_analyzer()
