import pandas as pd
import os
import time
from datetime import datetime
from playwright.sync_api import sync_playwright

def verify_website_accurate(url, hotel_name=''):
    """Thorough verification of a single website."""
    result = {
        'Website URL': url,
        'Hotel Name': hotel_name,
        'FAQ Page URL': '',
        'FAQ Location': 'not_found',
        'Watermark Status': 'No',
        'FAQ in Footer': 'No',
        'FAQ Title H1 Tag': 'Not Found',
        'FAQ Questions H2 Tag': 'Not Found',
        'FAQ Title Text': 'No title found',
        'URL Contains FAQ': 'No',
        'Title Format Correct': 'No',
        'Notes': '',
        'Verification_Details': ''
    }
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            print(f"\n=== VERIFYING: {hotel_name} ===")
            print(f"URL: {url}")
            
            # Load main page
            page.goto(url, timeout=30000)
            time.sleep(3)
            
            # Get page title
            title = page.title()
            print(f"Page Title: {title}")
            
            # Get all text content for analysis
            page_text = page.text_content('body').lower()
            
            # STEP 1: Check if FAQ exists on main page
            print("\n--- Step 1: Checking main page for FAQ content ---")
            
            # Look for FAQ indicators on main page
            faq_indicators = ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen', 'perguntas']
            main_page_has_faq = any(indicator in page_text for indicator in faq_indicators)
            
            # Look for actual questions (headings with ?)
            question_headings = page.evaluate("""() => {
                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .filter(el => el.textContent.includes('?'));
                return questions.map(q => ({
                    text: q.textContent.trim(),
                    tagName: q.tagName.toUpperCase()
                }));
            }""")
            
            print(f"Main page has FAQ indicators: {main_page_has_faq}")
            print(f"Questions found on main page: {len(question_headings)}")
            for q in question_headings[:3]:  # Show first 3
                print(f"  - {q['tagName']}: {q['text']}")
            
            # Look for FAQ headings on main page
            faq_headings_main = page.evaluate("""() => {
                const headings = [];
                for (let level = 1; level <= 6; level++) {
                    const elements = Array.from(document.querySelectorAll(`h${level}`));
                    elements.forEach(el => {
                        const text = el.textContent.trim().toLowerCase();
                        if (text.includes('faq') || text.includes('preguntas') || text.includes('questions') || 
                            text.includes('domande') || text.includes('fragen') || text.includes('perguntas')) {
                            headings.push({
                                level: level,
                                text: el.textContent.trim(),
                                tagName: el.tagName.toUpperCase()
                            });
                        }
                    });
                }
                return headings;
            }""")
            
            print(f"FAQ headings on main page: {len(faq_headings_main)}")
            for h in faq_headings_main:
                print(f"  - {h['tagName']}: {h['text']}")
            
            # If FAQ found on main page, that's our primary finding
            if main_page_has_faq and (question_headings or faq_headings_main):
                result['FAQ Page URL'] = url
                result['FAQ Location'] = 'homepage'
                result['Notes'] = 'FAQ content verified on main page'
                
                if faq_headings_main:
                    result['FAQ Title H1 Tag'] = faq_headings_main[0]['tagName']
                    result['FAQ Title Text'] = faq_headings_main[0]['text']
                
                if question_headings:
                    result['FAQ Questions H2 Tag'] = question_headings[0]['tagName']
                
                print(f"*** CONFIRMED: FAQ on main page ***")
                
            else:
                # STEP 2: Look for dedicated FAQ pages via links
                print("\n--- Step 2: Looking for dedicated FAQ pages ---")
                
                # Get all links on the page
                links = page.evaluate("""() => {
                    const links = Array.from(document.querySelectorAll('a[href]'));
                    return links.map(link => ({
                        href: link.href,
                        text: link.textContent.trim().toLowerCase(),
                        selector: link.getAttribute('class') || ''
                    }));
                }""")
                
                print(f"Total links found: {len(links)}")
                
                # Find potential FAQ links
                potential_faq_links = []
                for link in links:
                    text = link['text']
                    href = link['href']
                    
                    if any(indicator in text for indicator in faq_indicators):
                        potential_faq_links.append(link)
                        print(f"Potential FAQ link: '{text}' -> {href}")
                
                # Test each potential FAQ link
                verified_faq_page = None
                for link in potential_faq_links:
                    href = link['href']
                    text = link['text']
                    
                    try:
                        print(f"\nTesting: {href}")
                        response = page.request.get(href, timeout=8000)
                        if response.status == 200:
                            print(f"  Accessible (status {response.status})")
                            
                            # Navigate to check content
                            current_url = page.url
                            page.goto(href, timeout=12000)
                            time.sleep(3)
                            
                            # Check if this is actually a FAQ page
                            faq_page_text = page.text_content('body').lower()
                            page_has_faq_content = any(indicator in faq_page_text for indicator in faq_indicators)
                            
                            # Look for questions on this page
                            page_questions = page.evaluate("""() => {
                                const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                    .filter(el => el.textContent.includes('?'));
                                return questions.length;
                            }""")
                            
                            print(f"  Page has FAQ content: {page_has_faq_content}")
                            print(f"  Questions on page: {page_questions}")
                            
                            if page_has_faq_content or page_questions > 0:
                                # This is a real FAQ page
                                verified_faq_page = href
                                result['FAQ Page URL'] = href
                                result['FAQ Location'] = 'dedicated_page'
                                result['URL Contains FAQ'] = 'Yes'
                                result['Notes'] = f'Dedicated FAQ page verified: {text}'
                                
                                print(f"  *** CONFIRMED: Real FAQ page found! ***")
                                
                                # Analyze headings on FAQ page
                                faq_headings_dedicated = page.evaluate("""() => {
                                    const headings = [];
                                    for (let level = 1; level <= 6; level++) {
                                        const elements = Array.from(document.querySelectorAll(`h${level}`));
                                        elements.forEach(el => {
                                            const text = el.textContent.trim().toLowerCase();
                                            if (text.includes('faq') || text.includes('preguntas') || text.includes('questions')) {
                                                headings.push({
                                                    level: level,
                                                    text: el.textContent.trim(),
                                                    tagName: el.tagName.toUpperCase()
                                                });
                                            }
                                        });
                                    }
                                    return headings;
                                }""")
                                
                                if faq_headings_dedicated:
                                    result['FAQ Title H1 Tag'] = faq_headings_dedicated[0]['tagName']
                                    result['FAQ Title Text'] = faq_headings_dedicated[0]['text']
                                    print(f"  FAQ Title: {faq_headings_dedicated[0]['text']}")
                                
                                if page_questions > 0:
                                    page_question_tags = page.evaluate("""() => {
                                        const questions = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                                            .filter(el => el.textContent.includes('?'));
                                        return questions.map(q => q.tagName.toUpperCase());
                                    }""")
                                    if page_question_tags:
                                        result['FAQ Questions H2 Tag'] = page_question_tags[0]
                                
                                page.goto(current_url)  # Go back
                                break
                            else:
                                print(f"  Not a FAQ page, going back...")
                                page.goto(current_url)
                        else:
                            print(f"  Not accessible (status {response.status})")
                    except Exception as e:
                        print(f"  Error checking link: {str(e)}")
                        continue
                
                if not verified_faq_page:
                    print("No verified FAQ page found")
                    result['Notes'] = 'No FAQ content found on main page or dedicated pages'
            
            # STEP 3: Check footer for FAQ links
            print("\n--- Step 3: Checking footer ---")
            footer_selectors = ['footer', '.footer', '#footer']
            for selector in footer_selectors:
                try:
                    footer = page.locator(selector).first
                    if footer.count() > 0:
                        footer_text = footer.text_content().lower()
                        if any(indicator in footer_text for indicator in faq_indicators):
                            result['FAQ in Footer'] = 'Yes'
                            print(f"FAQ found in footer: {selector}")
                            break
                except:
                    continue
            
            # STEP 4: Check for watermark
            print("\n--- Step 4: Checking for watermark ---")
            watermark_texts = [
                "Dynamic FAQ for hotels powered by Quicktext",
                "FAQ dynamique pour hôtels générée par Quicktext",
                "Preguntas frecuentes dinámicas para hoteles desarrolladas por Quicktext",
                "FAQ dinamico per hotel generato da Quicktext",
                "Dynamische FAQ für Hotels powered by Quicktext",
                "FAQ dinâmica para hotéis desenvolvida por Quicktext"
            ]
            
            for watermark in watermark_texts:
                if watermark.lower() in page_text:
                    result['Watermark Status'] = 'Yes'
                    print(f"Watermark detected: {watermark}")
                    break
            
            # STEP 5: Check title format compliance
            print("\n--- Step 5: Checking title format ---")
            title_lower = title.lower()
            title_has_faq = any(indicator in title_lower for indicator in faq_indicators)
            title_has_official = any(indicator in title_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
            
            # Check hotel name in title
            hotel_name_words = hotel_name.lower().split()
            title_has_hotel = any(word in title_lower for word in hotel_name_words if len(word) > 2)
            
            print(f"Title has FAQ: {title_has_faq}")
            print(f"Title has official: {title_has_official}")
            print(f"Title has hotel name: {title_has_hotel}")
            
            if title_has_faq and title_has_official and title_has_hotel:
                result['Title Format Correct'] = 'Yes'
                print("*** Title is COMPLIANT ***")
            
            # Special case: Check FAQ heading for compliance
            if result['FAQ Title Text'] and result['FAQ Title Text'] != 'No title found':
                title_text_lower = result['FAQ Title Text'].lower()
                faq_heading_has_faq = any(indicator in title_text_lower for indicator in faq_indicators)
                faq_heading_has_official = any(indicator in title_text_lower for indicator in ['official', 'officiel', 'oficial', 'ufficiale', 'offiziell'])
                faq_heading_has_hotel = any(word in title_text_lower for word in hotel_name_words if len(word) > 2)
                
                if faq_heading_has_faq and faq_heading_has_official and faq_heading_has_hotel:
                    result['Title Format Correct'] = 'Yes'
                    result['Notes'] += ' - FAQ heading is compliant'
                    print("*** FAQ heading is COMPLIANT ***")
            
            # Compile verification details
            result['Verification_Details'] = f"Main page FAQ: {main_page_has_faq}, Questions: {len(question_headings)}, FAQ headings: {len(faq_headings_main)}, Potential links: {len(potential_faq_links)}"
            
            browser.close()
            
    except Exception as e:
        print(f"ERROR during verification: {str(e)}")
        result['Notes'] = f"Error: {str(e)}"
        result['Verification_Details'] = f"Verification failed: {str(e)}"
    
    # Print final result
    print(f"\n=== FINAL RESULT ===")
    print(f"FAQ Page URL: {result['FAQ Page URL'] or 'None'}")
    print(f"FAQ Location: {result['FAQ Location']}")
    print(f"FAQ Title: {result['FAQ Title Text']}")
    print(f"Watermark: {result['Watermark Status']}")
    print(f"Notes: {result['Notes']}")
    print(f"Details: {result['Verification_Details']}")
    
    return result

def verify_first_10_from_corrections():
    """Verify first 10 websites from corrections sheet."""
    
    # Read corrections sheet
    df = pd.read_excel('corrections_sheet.xlsx')
    
    results = []
    
    print("=== VERIFYING FIRST 10 WEBSITES ===")
    print("Comparing with corrections sheet data...")
    
    for idx in range(10):
        row = df.iloc[idx]
        url = row['Website URL']
        hotel_name = row['Hotel Name']
        
        print(f"\n{'='*60}")
        print(f"WEBSITE {idx + 1}/10: {hotel_name}")
        print(f"{'='*60}")
        
        # Get current data from corrections sheet
        current_data = {
            'FAQ Page URL': row['FAQ Page URL'] if pd.notna(row['FAQ Page URL']) else '',
            'FAQ Location': row['FAQ Location'],
            'Watermark Status': row['Watermark Status'],
            'FAQ in Footer': row['FAQ in Footer'],
            'FAQ Title H1 Tag': row['FAQ Title H1 Tag'],
            'FAQ Questions H2 Tag': row['FAQ Questions H2 Tag'],
            'FAQ Title Text': row['FAQ Title Text'] if pd.notna(row['FAQ Title Text']) else '',
            'URL Contains FAQ': row['URL Contains FAQ'],
            'Title Format Correct': row['Title Format Correct'],
            'Notes': row['Notes'] if pd.notna(row['Notes']) else ''
        }
        
        print(f"\n--- CURRENT DATA FROM CORRECTIONS SHEET ---")
        for key, value in current_data.items():
            if value:
                print(f"{key}: {value}")
        
        # Verify with fresh analysis
        print(f"\n--- FRESH VERIFICATION ---")
        verified_result = verify_website_accurate(url, str(hotel_name))
        
        # Compare results
        print(f"\n--- COMPARISON ---")
        differences = []
        
        for key in ['FAQ Page URL', 'FAQ Location', 'Watermark Status', 'FAQ in Footer', 
                   'FAQ Title H1 Tag', 'FAQ Questions H2 Tag', 'FAQ Title Text', 
                   'URL Contains FAQ', 'Title Format Correct']:
            
            current_val = str(current_data.get(key, '')).strip()
            verified_val = str(verified_result.get(key, '')).strip()
            
            if current_val != verified_val:
                differences.append(f"{key}: Sheet='{current_val}' vs Verified='{verified_val}'")
                print(f"MISMATCH - {key}:")
                print(f"  Sheet: {current_val}")
                print(f"  Verified: {verified_val}")
            else:
                print(f"MATCH - {key}: {current_val}")
        
        if differences:
            print(f"\n*** {len(differences)} DIFFERENCES FOUND ***")
            for diff in differences:
                print(f"  - {diff}")
        else:
            print(f"\n*** NO DIFFERENCES - DATA MATCHES ***")
        
        # Add comparison result to verified data
        verified_result['Sheet_Data'] = str(current_data)
        verified_result['Differences'] = str(differences) if differences else 'No differences'
        
        results.append(verified_result)
        
        # Brief pause between sites
        time.sleep(2)
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"verification_comparison_first_10_{timestamp}.xlsx"
    
    result_df = pd.DataFrame(results)
    
    column_order = [
        'Website URL', 'Hotel Name', 'FAQ Page URL', 'FAQ Location',
        'Watermark Status', 'FAQ in Footer', 'FAQ Title H1 Tag',
        'FAQ Questions H2 Tag', 'FAQ Title Text', 'URL Contains FAQ',
        'Title Format Correct', 'Notes', 'Verification_Details',
        'Sheet_Data', 'Differences'
    ]
    
    result_df = result_df[column_order]
    result_df.to_excel(output_file, index=False)
    
    # Copy to Downloads
    import shutil
    downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\verification_comparison_first_10_{timestamp}.xlsx"
    shutil.copy(output_file, downloads_file)
    
    print(f"\n{'='*60}")
    print(f"VERIFICATION COMPLETE!")
    print(f"Results saved to: {output_file}")
    print(f"Also copied to Downloads: {downloads_file}")
    
    # Summary
    total_differences = sum(1 for r in results if r.get('Differences') != 'No differences')
    print(f"\nSummary:")
    print(f"- Total verified: {len(results)}")
    print(f"- Sites with differences: {total_differences}")
    print(f"- Sites matching: {len(results) - total_differences}")
    
    return result_df

if __name__ == "__main__":
    verify_first_10_from_corrections()
