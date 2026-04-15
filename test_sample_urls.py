import pandas as pd
from datetime import datetime
from qseo_analyzer_enhanced import analyze_hotel_website

def test_sample_urls():
    """Test the Q-SEO analyzer on a sample of hotel URLs."""
    # Sample hotel URLs with their names
    sample_urls = [
        {"URL": "https://en.bastionluxuryhotel.com/", "hotel_name": "Bastion Luxury Hotel"},
        {"URL": "https://www.hyatt.com/", "hotel_name": "Hyatt"},
        {"URL": "https://www.marriott.com/", "hotel_name": "Marriott"},
        {"URL": "https://www.hilton.com/", "hotel_name": "Hilton"},
        {"URL": "https://www.accor.com/", "hotel_name": "Accor"},
        {"URL": "https://www.ihg.com/", "hotel_name": "IHG"},
        {"URL": "https://www.ritzcarlton.com/", "hotel_name": "Ritz-Carlton"},
        {"URL": "https://www.fourseasons.com/", "hotel_name": "Four Seasons"},
        {"URL": "https://www.radissonhotels.com/", "hotel_name": "Radisson"},
        {"URL": "https://www.bestwestern.com/", "hotel_name": "Best Western"}
    ]
    
    # Convert to DataFrame
    df = pd.DataFrame(sample_urls)
    
    # Initialize results list
    results = []
    
    print("Starting Q-SEO analysis on sample URLs...\n")
    
    # Process each URL
    for _, row in df.iterrows():
        url = row['URL']
        hotel_name = row['hotel_name']
        
        print(f"Analyzing: {hotel_name} - {url}")
        
        try:
            # Analyze the URL
            result = analyze_hotel_website(url, hotel_name)
            results.append(result)
            
            # Print summary
            print(f"  - FAQ Found: {'Yes' if result.get('faq_page_url') else 'No'}")
            print(f"  - Location: {result.get('faq_location', 'N/A')}")
            print(f"  - Title Format: {'Correct' if result.get('title_correct_format') else 'Incorrect'}")
            print()
            
            # Save progress after each URL
            if results:
                output_file = f"qseo_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                pd.DataFrame(results).to_excel(output_file, index=False)
                
        except Exception as e:
            print(f"  - Error: {str(e)}\n")
            results.append({
                'url': url,
                'hotel_name': hotel_name,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
    
    # Save final results
    if results:
        output_file = f"qseo_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        pd.DataFrame(results).to_excel(output_file, index=False)
        print(f"\nAnalysis complete! Results saved to: {output_file}")
    else:
        print("\nNo results to save.")

if __name__ == "__main__":
    test_sample_urls()
