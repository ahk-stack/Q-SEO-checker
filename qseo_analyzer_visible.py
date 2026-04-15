# ... (previous imports remain the same)

async def analyze_website_with_playwright(url, hotel_name):
    """Analyze a website for Q-SEO implementation using Playwright with visible browser"""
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
            # Launch browser in non-headless mode to see the browser
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # Set a larger viewport size for better visibility
                await page.set_viewport_size({"width": 1280, "height": 800})
                
                # Navigate to homepage
                logger.info(f"Navigating to {url}")
                await page.goto(url, timeout=30000)
                
                # Add a small delay to see the page
                await asyncio.sleep(2)
                
                # Rest of the analysis code remains the same...
                
            except Exception as e:
                results['analysis_notes'].append(f"Error during analysis: {str(e)}")
            
            finally:
                # Don't close the browser immediately - let the user see it
                # await browser.close()
                logger.info("Analysis complete. Browser window remains open for inspection.")
    
    except Exception as e:
        results['analysis_notes'].append(f"Playwright error: {str(e)}")
    
    return results

# Rest of the script remains the same...
