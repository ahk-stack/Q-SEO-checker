from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import pandas as pd
from urllib.parse import urlparse, urljoin, unquote
import time
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union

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

class QSEOAnalyzer:
    def __init__(self, headless: bool = True, timeout: int = 30000):
        """Initialize the Q-SEO Analyzer.
        
        Args:
            headless: Whether to run browser in headless mode
            timeout: Default timeout for page operations in milliseconds
        """
        self.headless = headless
        self.timeout = timeout
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=headless)
        self.context = self.browser.new_context(viewport={'width': 1920, 'height': 1080})
        self.page = self.context.new_page()
        
        # Configure common user agent
        self.page.set_extra_http_headers({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def close(self):
        """Close browser and cleanup resources."""
        try:
            self.page.close()
            self.context.close()
            self.browser.close()
            self.playwright.stop()
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")
    
    def analyze_url(self, url: str, hotel_name: str = '') -> Dict:
        """Analyze a single URL for Q-SEO compliance.
        
        Args:
            url: The URL to analyze
            hotel_name: Optional hotel name for validation
            
        Returns:
            Dictionary with analysis results
        """
        logger.info(f"Analyzing URL: {url}")
        
        try:
            # Initialize result dictionary
            result = {
                'url': url,
                'hotel_name': hotel_name,
                'timestamp': datetime.now().isoformat(),
                'error': None,
                'faq_page_url': None,
                'faq_location': 'not_found',
                'has_quicktext_script': False,
                'has_watermark': False,
                'title_correct_format': False,
                'title_actual': '',
                'h1_count': 0,
                'has_h1': False,
                'h2_count': 0,
                'has_h2_questions': False,
                'faq_question_count': 0,
                'faq_in_footer': False,
                'faq_url_contains_faq': False,
                'analysis_notes': []
            }
            
            # Load the page
            try:
                self.page.goto(url, timeout=self.timeout)
                time.sleep(2)  # Allow for dynamic content to load
            except PlaywrightTimeoutError:
                result['error'] = "Page load timed out"
                logger.error(f"Timeout loading {url}")
                return result
            except Exception as e:
                result['error'] = f"Error loading page: {str(e)}"
                logger.error(f"Error loading {url}: {str(e)}")
                return result
            
            # Check for quicktext script
            result['has_quicktext_script'] = self._detect_quicktext_script()
            
            # Check for watermark
            result['has_watermark'] = self._detect_watermark()
            
            # Analyze headings
            heading_analysis = self._analyze_headings()
            result.update(heading_analysis)
            
            # Validate title format
            title_analysis = self._validate_title_format(hotel_name)
            result.update(title_analysis)
            
            # Check for FAQ in footer
            result['faq_in_footer'] = self._check_footer_faq()
            
            # Find FAQ page
            faq_analysis = self._find_faq_page(url)
            result.update(faq_analysis)
            
            # If FAQ page was found, analyze it
            if result['faq_page_url'] and result['faq_page_url'] != url:
                try:
                    self.page.goto(result['faq_page_url'], timeout=self.timeout)
                    time.sleep(2)
                    
                    # Re-analyze headings on FAQ page
                    faq_heading_analysis = self._analyze_headings()
                    result.update({
                        'faq_h1_count': faq_heading_analysis.get('h1_count', 0),
                        'faq_has_h1': faq_heading_analysis.get('has_h1', False),
                        'faq_h2_count': faq_heading_analysis.get('h2_count', 0),
                        'faq_has_h2_questions': faq_heading_analysis.get('has_h2_questions', False),
                        'faq_question_count': faq_heading_analysis.get('faq_question_count', 0)
                    })
                    
                except Exception as e:
                    result['analysis_notes'].append(f"Error analyzing FAQ page: {str(e)}")
            
            return result
            
        except Exception as e:
            error_msg = f"Unexpected error analyzing {url}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'url': url,
                'hotel_name': hotel_name,
                'error': error_msg,
                'timestamp': datetime.now().isoformat()
            }
    
    def _detect_quicktext_script(self) -> bool:
        """Check if Quicktext script is present on the page."""
        try:
            # Check for Quicktext script
            script_check = self.page.evaluate("""() => {
                const scripts = Array.from(document.scripts);
                return scripts.some(script => 
                    script.src && script.src.includes('quicktext')
                );
            }""")
            
            # Also check for common Quicktext elements
            quicktext_elements = self.page.locator("[class*='quicktext'], [id*='quicktext']")
            has_quicktext_elements = quicktext_elements.count() > 0
            
            return script_check or has_quicktext_elements
            
        except Exception as e:
            logger.warning(f"Error detecting Quicktext script: {str(e)}")
            return False
    
    def _detect_watermark(self) -> bool:
        """Check if Quicktext watermark is present on the page."""
        try:
            # Check for common watermark elements
            watermark_selectors = [
                "[class*='qt-watermark']",
                "[id*='qt-watermark']",
                "[class*='quicktext-watermark']",
                "[id*='quicktext-watermark']",
                "text=Powered by Quicktext",
                "text=Quicktext"
            ]
            
            for selector in watermark_selectors:
                try:
                    if self.page.locator(selector).count() > 0:
                        return True
                except:
                    continue
                    
            return False
            
        except Exception as e:
            logger.warning(f"Error detecting watermark: {str(e)}")
            return False
    
    def _analyze_headings(self) -> Dict:
        """Analyze heading structure on the page."""
        try:
            # Get all headings
            headings = self.page.evaluate("""() => {
                const headings = [];
                for (let level = 1; level <= 6; level++) {
                    const elements = Array.from(document.querySelectorAll(`h${level}`));
                    elements.forEach(el => {
                        headings.push({
                            level: level,
                            text: el.textContent.trim(),
                            html: el.outerHTML,
                            id: el.id || '',
                            classList: Array.from(el.classList)
                        });
                    });
                }
                return headings;
            }""")
            
            # Count headings by level
            h1_count = sum(1 for h in headings if h['level'] == 1)
            h2_count = sum(1 for h in headings if h['level'] == 2)
            
            # Check for questions in h2 tags
            has_h2_questions = any(
                h['level'] == 2 and 
                any(q in h['text'].lower() for q in ['?', 'what', 'how', 'why', 'when', 'where', 'who', 'which'])
                for h in headings
            )
            
            # Count potential FAQ questions (h2-h6 with question marks)
            faq_question_count = sum(
                1 for h in headings 
                if h['level'] >= 2 and 
                   h['level'] <= 6 and 
                   '?' in h['text']
            )
            
            return {
                'h1_count': h1_count,
                'has_h1': h1_count > 0,
                'h2_count': h2_count,
                'has_h2_questions': has_h2_questions,
                'faq_question_count': faq_question_count,
                'all_headings': headings
            }
            
        except Exception as e:
            logger.warning(f"Error analyzing headings: {str(e)}")
            return {
                'h1_count': 0,
                'has_h1': False,
                'h2_count': 0,
                'has_h2_questions': False,
                'faq_question_count': 0,
                'all_headings': []
            }
    
    def _validate_title_format(self, hotel_name: str) -> Dict:
        """Validate the page title format."""
        try:
            title = self.page.title()
            title_lower = title.lower()
            
            # Check for required elements
            has_official = 'official' in title_lower
            has_faq = any(term in title_lower for term in ['faq', 'faqs', 'f.a.q', 'f.a.q.s', 'preguntas frecuentes'])
            has_hotel_name = hotel_name.lower() in title_lower if hotel_name else False
            
            # Check if title follows the correct format
            correct_format = all([has_official, has_faq, has_hotel_name]) if hotel_name else all([has_official, has_faq])
            
            return {
                'title_actual': title,
                'title_correct_format': correct_format,
                'title_has_official': has_official,
                'title_has_faq': has_faq,
                'title_has_hotel_name': has_hotel_name
            }
            
        except Exception as e:
            logger.warning(f"Error validating title format: {str(e)}")
            return {
                'title_actual': '',
                'title_correct_format': False,
                'title_has_official': False,
                'title_has_faq': False,
                'title_has_hotel_name': False
            }
    
    def _check_footer_faq(self) -> bool:
        """Check if there's a FAQ link in the footer."""
        try:
            # Common footer selectors
            footer_selectors = [
                'footer',
                '.footer',
                '#footer',
                'div.footer',
                'footer.footer',
                'div[class*="footer"]',
                'footer[class*="footer"]'
            ]
            
            # FAQ link patterns
            faq_patterns = [
                'faq', 'f.a.q', 'faqs', 'f.a.q.s', 
                'preguntas frecuentes', 'preguntas-frecuentes',
                'questions fréquentes', 'questions-frequentes',
                'domande frequenti', 'domande-frequenti',
                'häufige fragen', 'haeufige-fragen'
            ]
            
            # Check each footer selector
            for selector in footer_selectors:
                try:
                    footer = self.page.locator(selector).first
                    if footer.count() > 0:
                        # Check for FAQ links in footer
                        for pattern in faq_patterns:
                            try:
                                link = footer.get_by_role('link', name=re.compile(pattern, re.IGNORECASE))
                                if link.count() > 0:
                                    return True
                            except:
                                continue
                except:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error checking footer FAQ: {str(e)}")
            return False
    
    def _find_faq_page(self, base_url: str) -> Dict:
        """Find the FAQ page by checking common locations and browsing the site."""
        result = {
            'faq_page_url': None,
            'faq_location': 'not_found',
            'faq_url_contains_faq': False,
            'faq_found_by': None
        }
        
        try:
            # Common FAQ URL patterns
            faq_paths = [
                '/faq', '/faqs', '/f-a-q', '/f-a-q-s',
                '/preguntas-frecuentes', '/preguntas_frecuentes',
                '/questions-frequentes', '/questions_frequentes',
                '/domande-frequenti', '/domande_frequenti',
                '/haeufige-fragen', '/haeufige_fragen'
            ]
            
            # Check current URL first
            current_url = self.page.url
            if any(path in current_url.lower() for path in faq_paths):
                result.update({
                    'faq_page_url': current_url,
                    'faq_location': 'current_page',
                    'faq_url_contains_faq': True,
                    'faq_found_by': 'current_url'
                })
                return result
            
            # Check for FAQ links in navigation
            nav_links = self.page.locator('nav a, .nav a, #nav a, [role="navigation"] a')
            for i in range(min(50, nav_links.count())):  # Limit to first 50 links
                try:
                    link = nav_links.nth(i)
                    href = link.get_attribute('href')
                    text = link.text_content().lower()
                    
                    if not href:
                        continue
                        
                    # Check if link text suggests it's an FAQ link
                    if any(term in text for term in ['faq', 'f.a.q', 'preguntas', 'questions', 'domande', 'fragen']):
                        # Resolve relative URLs
                        if not href.startswith(('http://', 'https://')):
                            href = urljoin(base_url, href)
                        
                        # Validate the URL
                        if self._validate_faq_url(href):
                            result.update({
                                'faq_page_url': href,
                                'faq_location': 'dedicated_page',
                                'faq_url_contains_faq': any(path in href.lower() for path in faq_paths),
                                'faq_found_by': 'nav_link'
                            })
                            return result
                except:
                    continue
            
            # If no FAQ found in navigation, try common FAQ URLs
            for path in faq_paths:
                faq_url = urljoin(base_url, path)
                if self._validate_faq_url(faq_url):
                    result.update({
                        'faq_page_url': faq_url,
                        'faq_location': 'dedicated_page',
                        'faq_url_contains_faq': True,
                        'faq_found_by': 'common_path'
                    })
                    return result
            
            # If still no FAQ found, check if current page has FAQ content
            if self._page_has_faq_content():
                result.update({
                    'faq_page_url': current_url,
                    'faq_location': 'current_page',
                    'faq_found_by': 'content_analysis'
                })
                return result
            
            return result
            
        except Exception as e:
            logger.warning(f"Error finding FAQ page: {str(e)}")
            return result
    
    def _validate_faq_url(self, url: str) -> bool:
        """Validate if a URL is a valid FAQ page."""
        try:
            # Skip if URL is invalid
            if not url or not url.startswith(('http://', 'https://')):
                return False
            
            # Check if URL is accessible
            response = self.page.request.get(url, timeout=10000)
            if response.status != 200:
                return False
            
            # Check if page has FAQ content
            self.page.goto(url, timeout=15000)
            time.sleep(1)  # Allow for dynamic content to load
            
            return self._page_has_faq_content()
            
        except Exception as e:
            logger.warning(f"Error validating FAQ URL {url}: {str(e)}")
            return False
    
    def _page_has_faq_content(self) -> bool:
        """Check if the current page has FAQ content."""
        try:
            # Check for common FAQ section headings
            faq_heading_patterns = [
                'faq', 'f.a.q', 'faqs', 'f.a.q.s',
                'preguntas frecuentes', 'preguntas-frecuentes',
                'questions fréquentes', 'questions-frequentes',
                'domande frequenti', 'domande-frequenti',
                'häufige fragen', 'haeufige-fragen',
                'frequently asked questions', 'common questions'
            ]
            
            # Check page title
            title = self.page.title().lower()
            if any(pattern in title for pattern in faq_heading_patterns):
                return True
            
            # Check headings
            headings = self.page.evaluate("""() => {
                return Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .map(el => el.textContent.trim().toLowerCase());
            }""")
            
            if any(any(pattern in heading for pattern in faq_heading_patterns) for heading in headings):
                return True
            
            # Check for common FAQ structures
            faq_containers = self.page.locator("[class*='faq'], [id*='faq'], [class*='question'], [id*='question']")
            if faq_containers.count() > 0:
                return True
            
            # Check for question-answer pairs
            questions = self.page.locator("h2, h3, h4, h5, h6, dt, [role='heading']")
            for i in range(min(10, questions.count())):  # Check first 10 headings
                try:
                    text = questions.nth(i).text_content().lower()
                    if any(q in text for q in ['?', 'what', 'how', 'why', 'when', 'where', 'who', 'which']):
                        return True
                except:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error checking FAQ content: {str(e)}")
            return False


def analyze_hotel_website(url: str, hotel_name: str = '') -> Dict:
    """Analyze a hotel website for Q-SEO compliance.
    
    Args:
        url: The URL to analyze
        hotel_name: Optional hotel name for validation
        
    Returns:
        Dictionary with analysis results
    """
    with QSEOAnalyzer() as analyzer:
        return analyzer.analyze_url(url, hotel_name)


def analyze_urls_from_file(file_path: str, output_file: str = None) -> pd.DataFrame:
    """Analyze multiple URLs from a file.
    
    Args:
        file_path: Path to input file (Excel or CSV)
        output_file: Path to save results (default: qseo_analysis_results_<timestamp>.xlsx)
        
    Returns:
        DataFrame with analysis results
    """
    # Read input file
    if file_path.endswith('.xlsx'):
        df = pd.read_excel(file_path)
    else:
        df = pd.read_csv(file_path)
    
    # Ensure required columns exist
    if 'URL' not in df.columns:
        raise ValueError("Input file must contain a 'URL' column")
    
    if 'hotel_name' not in df.columns:
        df['hotel_name'] = ''
    
    # Initialize results
    results = []
    
    # Process each URL
    with QSEOAnalyzer() as analyzer:
        for _, row in df.iterrows():
            url = row['URL']
            hotel_name = row.get('hotel_name', '')
            
            if pd.isna(url) or not isinstance(url, str) or not url.startswith('http'):
                logger.warning(f"Skipping invalid URL: {url}")
                continue
                
            try:
                logger.info(f"Analyzing: {url}")
                result = analyzer.analyze_url(url, hotel_name)
                results.append(result)
                
                # Save progress after each URL
                if results:
                    pd.DataFrame(results).to_excel(
                        output_file or f'qseo_analysis_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx',
                        index=False
                    )
                    
            except Exception as e:
                logger.error(f"Error analyzing {url}: {str(e)}")
                results.append({
                    'url': url,
                    'hotel_name': hotel_name,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
    
    return pd.DataFrame(results)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Q-SEO Analyzer')
    parser.add_argument('url', nargs='?', help='URL to analyze')
    parser.add_argument('--hotel', help='Hotel name')
    parser.add_argument('--input', help='Input file with URLs (Excel or CSV)')
    parser.add_argument('--output', help='Output file for results (Excel)')
    
    args = parser.parse_args()
    
    if args.input:
        # Process multiple URLs from file
        results = analyze_urls_from_file(args.input, args.output)
        print(f"\nAnalysis complete. Results saved to {args.output or 'qseo_analysis_results_*.xlsx'}")
    elif args.url:
        # Process single URL
        result = analyze_hotel_website(args.url, args.hotel or '')
        print("\nAnalysis Results:")
        for key, value in result.items():
            print(f"{key}: {value}")
    else:
        print("Please provide either a URL or an input file with --input")
        parser.print_help()
