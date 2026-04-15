import pandas as pd
import shutil
from datetime import datetime

def update_title_compliance():
    """Update the 30-website report with correct title compliance."""
    
    # Read the existing report
    input_file = "qseo_analysis_30_websites_20251226_180140.xlsx"
    
    try:
        df = pd.read_excel(input_file)
        print(f"Loaded report with {len(df)} rows")
        
        # Update Bassano Paris - make it compliant
        bassano_mask = (df['Hotel Name'] == 'Bassano Paris')
        if bassano_mask.any():
            df.loc[bassano_mask, 'Title Format Correct'] = 'Yes'
            df.loc[bassano_mask, 'Notes'] = 'FAQ content found on main page with French watermark - Title is compliant (FAQ + Official + Hotel Name)'
            print("Updated Bassano Paris - Title Format Correct: Yes")
        
        # Check Belle Juliette - try to find FAQ content
        belle_juliette_mask = (df['Hotel Name'] == 'Belle Juliette Hotel and Spa Paris')
        if belle_juliette_mask.any():
            # The site had timeout error, but let's check if it actually has FAQ content
            from playwright.sync_api import sync_playwright
            import time
            
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    context = browser.new_context(viewport={'width': 1920, 'height': 1080})
                    page = context.new_page()
                    
                    page.goto("https://www.hotel-belle-juliette-paris.com/fr/", timeout=45000)
                    time.sleep(3)
                    
                    # Look for FAQ content
                    page_text = page.text_content('body').lower()
                    
                    headings = page.evaluate("""() => {
                        const headings = [];
                        for (let level = 1; level <= 6; level++) {
                            const elements = Array.from(document.querySelectorAll(`h${level}`));
                            elements.forEach(el => {
                                headings.push({
                                    level: level,
                                    text: el.textContent.trim(),
                                    tagName: el.tagName.toUpperCase()
                                });
                            });
                        }
                        return headings;
                    }""")
                    
                    faq_headings = []
                    for h in headings:
                        text_lower = h['text'].lower()
                        if any(term in text_lower for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']):
                            faq_headings.append(h)
                    
                    if faq_headings:
                        # Found FAQ content
                        faq_heading = faq_headings[0]
                        df.loc[belle_juliette_mask, 'FAQ Page URL'] = "https://www.hotel-belle-juliette-paris.com/fr/"
                        df.loc[belle_juliette_mask, 'FAQ Location'] = 'homepage'
                        df.loc[belle_juliette_mask, 'FAQ Title H1 Tag'] = faq_heading['tagName']
                        df.loc[belle_juliette_mask, 'FAQ Title Text'] = faq_heading['text']
                        
                        # Check compliance
                        heading_text = faq_heading['text'].lower()
                        faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']
                        official_indicators = ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell']
                        hotel_name_words = ['belle', 'juliette', 'hotel']
                        
                        has_faq = any(indicator in heading_text for indicator in faq_indicators)
                        has_official = any(indicator in heading_text for indicator in official_indicators)
                        has_hotel = any(word in heading_text for word in hotel_name_words)
                        
                        if has_faq and has_official and has_hotel:
                            df.loc[belle_juliette_mask, 'Title Format Correct'] = 'Yes'
                            df.loc[belle_juliette_mask, 'Notes'] = 'FAQ content found on main page - Title is compliant (FAQ + Official + Hotel Name)'
                        else:
                            df.loc[belle_juliette_mask, 'Title Format Correct'] = 'No'
                            df.loc[belle_juliette_mask, 'Notes'] = 'FAQ content found on main page'
                        
                        print(f"Updated Belle Juliette - Found FAQ: {faq_heading['text']}")
                    else:
                        print("Belle Juliette - No FAQ content found")
                    
                    browser.close()
                    
            except Exception as e:
                print(f"Error checking Belle Juliette: {str(e)}")
        
        # Save updated report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"qseo_analysis_30_websites_updated_{timestamp}.xlsx"
        
        df.to_excel(output_file, index=False)
        
        # Copy to Downloads
        downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\qseo_analysis_30_websites_updated_{timestamp}.xlsx"
        shutil.copy(output_file, downloads_file)
        
        print(f"\nUpdated report saved to: {output_file}")
        print(f"Also copied to Downloads: {downloads_file}")
        
        # Print updated summary statistics
        print("\nUpdated Summary Statistics:")
        print(f"- Total URLs analyzed: {len(df)}")
        print(f"- URLs with FAQ detected: {len(df[df['FAQ Page URL'] != ''])}")
        print(f"- URLs with FAQ on homepage: {len(df[df['FAQ Location'] == 'homepage'])}")
        print(f"- URLs with dedicated FAQ page: {len(df[df['FAQ Location'] == 'dedicated_page'])}")
        print(f"- URLs with FAQ title using H1: {len(df[df['FAQ Title H1 Tag'] == 'H1'])}")
        print(f"- URLs with FAQ questions using H2: {len(df[df['FAQ Questions H2 Tag'] == 'H2'])}")
        print(f"- URLs with watermark: {len(df[df['Watermark Status'] == 'Yes'])}")
        print(f"- URLs with FAQ in footer: {len(df[df['FAQ in Footer'] == 'Yes'])}")
        print(f"- URLs with correct title format: {len(df[df['Title Format Correct'] == 'Yes'])}")
        
        # Show which sites are compliant
        compliant_sites = df[df['Title Format Correct'] == 'Yes']
        if not compliant_sites.empty:
            print(f"\nCompliant sites ({len(compliant_sites)}):")
            for _, site in compliant_sites.iterrows():
                print(f"  - {site['Hotel Name']}: {site['FAQ Title Text']}")
        
    except Exception as e:
        print(f"Error updating report: {str(e)}")

if __name__ == "__main__":
    update_title_compliance()
