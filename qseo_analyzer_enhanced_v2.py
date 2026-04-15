from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import pandas as pd
from urllib.parse import urlparse, urljoin, unquote
import time
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union
import unicodedata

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

class QSEOAnalyzerEnhanced:
    def __init__(self, headless: bool = True, timeout: int = 30000):
        """Initialize the Enhanced Q-SEO Analyzer."""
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
        
        # Enhanced multilingual dictionaries
        self.faq_terms = {
            'en': ['faq', 'faqs', 'f.a.q', 'f.a.q.s', 'frequently asked questions', 'common questions'],
            'es': ['preguntas frecuentes', 'preguntas-frecuentes', 'preguntas', 'dudas frecuentes'],
            'fr': ['questions fréquentes', 'questions-frequentes', 'questions', 'faq', 'foire aux questions'],
            'it': ['domande frequenti', 'domande-frequenti', 'domande', 'faq', 'richieste comuni'],
            'de': ['häufige fragen', 'haeufige-fragen', 'häufige fragen und antworten', 'faq'],
            'pt': ['perguntas frequentes', 'perguntas-frequentes', 'faq', 'dúvidas frequentes']
        }
        
        self.official_terms = {
            'en': ['official', 'officially'],
            'es': ['oficial', 'oficialmente'],
            'fr': ['officiel', 'officiellement'],
            'it': ['ufficiale', 'ufficialmente'],
            'de': ['offiziell', 'offiziell'],
            'pt': ['oficial', 'oficialmente']
        }
        
        # Watermark variations
        self.watermark_texts = [
            'Dynamic FAQ for hotels powered by Quicktext',
            'Dynamic FAQ powered by Quicktext',
            'FAQ powered by Quicktext',
            'Quicktext',
            'quicktext'
        ]
    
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
    
    def normalize_text(self, text: str) -> str:
        """Normalize text for better matching."""
        if not text:
            return ""
        # Remove accents and convert to lowercase
        text = unicodedata.normalize('NFKD', text.lower())
        text = text.encode('ascii', 'ignore').decode('ascii')
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text
    
    def analyze_url(self, url: str, hotel_name: str = '') -> Dict:
        """Analyze a single URL for Q-SEO compliance with enhanced detection."""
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
                'title_has_faq': False,
                'title_has_official': False,
                'title_has_hotel_name': False,
                'h1_count': 0,
                'has_h1': False,
                'h1_text': '',
                'h2_count': 0,
                'h2_text': '',
                'h3_count': 0,
                'h3_text': '',
                'h4_count': 0,
                'h4_text': '',
                'h5_count': 0,
                'h5_text': '',
                'h6_count': 0,
                'h6_text': '',
                'has_h2_questions': False,
                'faq_question_count': 0,
                'faq_in_footer': False,
                'faq_url_contains_faq': False,
                'faq_url_language_detected': '',
                'analysis_notes': []
            }
            
            # Load the page
            try:
                self.page.goto(url, timeout=self.timeout)
                time.sleep(3)  # Allow for dynamic content to load
            except PlaywrightTimeoutError:
                result['error'] = "Page load timed out"
                logger.error(f"Timeout loading {url}")
                return result
            except Exception as e:
                result['error'] = f"Error loading page: {str(e)}"
                logger.error(f"Error loading {url}: {str(e)}")
                return result
            
            # Check for quicktext script
            result['has_quicktext_script'] = self._detect_quicktext_script_enhanced()
            
            # Check for watermark with enhanced detection
            result['has_watermark'] = self._detect_watermark_enhanced()
            
            # Analyze headings with enhanced tag detection
            heading_analysis = self._analyze_headings_enhanced()
            result.update(heading_analysis)
            
            # Validate title format with enhanced multilingual support
            title_analysis = self._validate_title_format_enhanced(hotel_name)
            result.update(title_analysis)
            
            # Check for FAQ in footer with enhanced multilingual detection
            result['faq_in_footer'] = self._check_footer_faq_enhanced()
            
            # Find FAQ page with enhanced detection
            faq_analysis = self._find_faq_page_enhanced(url)
            result.update(faq_analysis)
            
            # If FAQ page was found and it's different from current URL, analyze it
            if result['faq_page_url'] and result['faq_page_url'] != url:
                try:
                    self.page.goto(result['faq_page_url'], timeout=self.timeout)
                    time.sleep(2)
                    
                    # Re-analyze headings on FAQ page
                    faq_heading_analysis = self._analyze_headings_enhanced()
                    result.update({
                        'faq_h1_count': faq_heading_analysis.get('h1_count', 0),
                        'faq_h1_text': faq_heading_analysis.get('h1_text', ''),
                        'faq_h2_count': faq_heading_analysis.get('h2_count', 0),
                        'faq_h2_text': faq_heading_analysis.get('h2_text', ''),
                        'faq_h3_count': faq_heading_analysis.get('h3_count', 0),
                        'faq_h3_text': faq_heading_analysis.get('h3_text', ''),
                        'faq_h4_count': faq_heading_analysis.get('h4_count', 0),
                        'faq_h4_text': faq_heading_analysis.get('h4_text', ''),
                        'faq_h5_count': faq_heading_analysis.get('h5_count', 0),
                        'faq_h5_text': faq_heading_analysis.get('h5_text', ''),
                        'faq_h6_count': faq_heading_analysis.get('h6_count', 0),
                        'faq_h6_text': faq_heading_analysis.get('h6_text', ''),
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
    
    def _detect_quicktext_script_enhanced(self) -> bool:
        """Enhanced detection of Quicktext script."""
        try:
            # Check for Quicktext script in various forms
            script_checks = self.page.evaluate("""() => {
                const scripts = Array.from(document.scripts);
                return scripts.some(script => {
                    const src = script.src ? script.src.toLowerCase() : '';
                    const content = script.textContent ? script.textContent.toLowerCase() : '';
                    return src.includes('quicktext') || 
                           content.includes('quicktext') ||
                           src.includes('qt-') ||
                           content.includes('qt-');
                });
            }""")
            
            # Check for Quicktext elements with various selectors
            quicktext_selectors = [
                "[class*='quicktext']", "[id*='quicktext']",
                "[class*='qt-']", "[id*='qt-']",
                "[data-qt]", "[data-quicktext]",
                ".quicktext-faq", "#quicktext-faq",
                ".qt-faq", "#qt-faq"
            ]
            
            for selector in quicktext_selectors:
                try:
                    if self.page.locator(selector).count() > 0:
                        return True
                except:
                    continue
            
            return script_checks
            
        except Exception as e:
            logger.warning(f"Error detecting Quicktext script: {str(e)}")
            return False
    
    def _detect_watermark_enhanced(self) -> bool:
        """Enhanced detection of Quicktext watermark."""
        try:
            # Check for exact watermark text
            page_text = self.page.text_content('body').lower()
            
            for watermark in self.watermark_texts:
                if watermark.lower() in page_text:
                    return True
            
            # Check for watermark in specific elements
            watermark_selectors = [
                ".qt-watermark", "#qt-watermark",
                ".quicktext-watermark", "#quicktext-watermark",
                "[class*='watermark']", "[id*='watermark']",
                "footer", ".footer", "#footer"
            ]
            
            for selector in watermark_selectors:
                try:
                    elements = self.page.locator(selector)
                    for i in range(min(elements.count(), 10)):  # Check first 10 elements
                        element_text = elements.nth(i).text_content().lower()
                        for watermark in self.watermark_texts:
                            if watermark.lower() in element_text:
                                return True
                except:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error detecting watermark: {str(e)}")
            return False
    
    def _analyze_headings_enhanced(self) -> Dict:
        """Enhanced heading analysis with precise tag detection."""
        try:
            # Get all headings with detailed information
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
                            classList: Array.from(el.classList),
                            tagName: el.tagName.toLowerCase()
                        });
                    });
                }
                return headings;
            }""")
            
            # Initialize result
            result = {
                'h1_count': 0, 'h1_text': '',
                'h2_count': 0, 'h2_text': '',
                'h3_count': 0, 'h3_text': '',
                'h4_count': 0, 'h4_text': '',
                'h5_count': 0, 'h5_text': '',
                'h6_count': 0, 'h6_text': '',
                'has_h2_questions': False,
                'faq_question_count': 0
            }
            
            # Process headings
            for h in headings:
                level = h['level']
                text = h['text']
                
                # Update counts and text for each level
                if level == 1:
                    result['h1_count'] += 1
                    if not result['h1_text']:
                        result['h1_text'] = text
                elif level == 2:
                    result['h2_count'] += 1
                    if not result['h2_text']:
                        result['h2_text'] = text
                elif level == 3:
                    result['h3_count'] += 1
                    if not result['h3_text']:
                        result['h3_text'] = text
                elif level == 4:
                    result['h4_count'] += 1
                    if not result['h4_text']:
                        result['h4_text'] = text
                elif level == 5:
                    result['h5_count'] += 1
                    if not result['h5_text']:
                        result['h5_text'] = text
                elif level == 6:
                    result['h6_count'] += 1
                    if not result['h6_text']:
                        result['h6_text'] = text
                
                # Check for questions
                if level >= 2 and '?' in text:
                    result['faq_question_count'] += 1
                    if level == 2:
                        result['has_h2_questions'] = True
            
            result['has_h1'] = result['h1_count'] > 0
            result['all_headings'] = headings
            
            return result
            
        except Exception as e:
            logger.warning(f"Error analyzing headings: {str(e)}")
            return {
                'h1_count': 0, 'h1_text': '', 'has_h1': False,
                'h2_count': 0, 'h2_text': '', 'h3_count': 0, 'h3_text': '',
                'h4_count': 0, 'h4_text': '', 'h5_count': 0, 'h5_text': '',
                'h6_count': 0, 'h6_text': '', 'has_h2_questions': False,
                'faq_question_count': 0, 'all_headings': []
            }
    
    def _validate_title_format_enhanced(self, hotel_name: str) -> Dict:
        """Enhanced title format validation with multilingual support."""
        try:
            title = self.page.title()
            normalized_title = self.normalize_text(title)
            
            # Check for FAQ terms in all languages
            has_faq = False
            faq_language = None
            for lang, terms in self.faq_terms.items():
                for term in terms:
                    if self.normalize_text(term) in normalized_title:
                        has_faq = True
                        faq_language = lang
                        break
                if has_faq:
                    break
            
            # Check for official terms in all languages
            has_official = False
            for lang, terms in self.official_terms.items():
                for term in terms:
                    if self.normalize_text(term) in normalized_title:
                        has_official = True
                        break
                if has_official:
                    break
            
            # Check for hotel name
            has_hotel_name = False
            if hotel_name:
                normalized_hotel_name = self.normalize_text(hotel_name)
                has_hotel_name = normalized_hotel_name in normalized_title
            
            # Determine if format is correct
            correct_format = has_faq and has_official and (has_hotel_name if hotel_name else True)
            
            return {
                'title_actual': title,
                'title_correct_format': correct_format,
                'title_has_faq': has_faq,
                'title_has_official': has_official,
                'title_has_hotel_name': has_hotel_name,
                'title_faq_language': faq_language
            }
            
        except Exception as e:
            logger.warning(f"Error validating title format: {str(e)}")
            return {
                'title_actual': '',
                'title_correct_format': False,
                'title_has_faq': False,
                'title_has_official': False,
                'title_has_hotel_name': False,
                'title_faq_language': None
            }
    
    def _check_footer_faq_enhanced(self) -> bool:
        """Enhanced footer FAQ detection with multilingual support."""
        try:
            # Common footer selectors
            footer_selectors = [
                'footer', '.footer', '#footer',
                'div.footer', 'footer.footer',
                'div[class*="footer"]', 'footer[class*="footer"]',
                'div[class*="foot"]', 'footer[class*="foot"]',
                '.site-footer', '#site-footer'
            ]
            
            # Check each footer selector
            for selector in footer_selectors:
                try:
                    footer = self.page.locator(selector).first
                    if footer.count() > 0:
                        # Check for FAQ links in footer with multilingual support
                        for lang, terms in self.faq_terms.items():
                            for term in terms:
                                try:
                                    # Check for links containing FAQ terms
                                    link = footer.get_by_role('link', name=re.compile(term, re.IGNORECASE))
                                    if link.count() > 0:
                                        return True
                                    
                                    # Check for text containing FAQ terms
                                    text_elements = footer.locator(f"text={re.compile(term, re.IGNORECASE)}")
                                    if text_elements.count() > 0:
                                        return True
                                except:
                                    continue
                except:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error checking footer FAQ: {str(e)}")
            return False
    
    def _find_faq_page_enhanced(self, base_url: str) -> Dict:
        """Enhanced FAQ page finding with multilingual support."""
        result = {
            'faq_page_url': None,
            'faq_location': 'not_found',
            'faq_url_contains_faq': False,
            'faq_url_language_detected': '',
            'faq_found_by': None
        }
        
        try:
            # Check current URL first
            current_url = self.page.url
            current_url_lower = current_url.lower()
            
            # Check if current URL contains FAQ terms
            for lang, terms in self.faq_terms.items():
                for term in terms:
                    normalized_term = self.normalize_text(term)
                    if normalized_term in self.normalize_text(current_url):
                        result.update({
                            'faq_page_url': current_url,
                            'faq_location': 'current_page',
                            'faq_url_contains_faq': True,
                            'faq_url_language_detected': lang,
                            'faq_found_by': 'current_url'
                        })
                        return result
            
            # Enhanced navigation search
            nav_selectors = [
                'nav a', '.nav a', '#nav a', '[role="navigation"] a',
                '.menu a', '#menu a', '.navigation a', '#navigation a',
                'header a', '.header a', '#header a',
                '.main-menu a', '#main-menu a'
            ]
            
            for nav_selector in nav_selectors:
                try:
                    nav_links = self.page.locator(nav_selector)
                    for i in range(min(50, nav_links.count())):  # Limit to first 50 links
                        try:
                            link = nav_links.nth(i)
                            href = link.get_attribute('href')
                            text = link.text_content()
                            
                            if not href or not text:
                                continue
                            
                            # Check if link text suggests it's an FAQ link
                            for lang, terms in self.faq_terms.items():
                                for term in terms:
                                    if self.normalize_text(term) in self.normalize_text(text):
                                        # Resolve relative URLs
                                        if not href.startswith(('http://', 'https://')):
                                            href = urljoin(base_url, href)
                                        
                                        # Validate the URL
                                        if self._validate_faq_url_enhanced(href):
                                            result.update({
                                                'faq_page_url': href,
                                                'faq_location': 'dedicated_page',
                                                'faq_url_contains_faq': any(
                                                    self.normalize_text(t) in self.normalize_text(href) 
                                                    for t in self.faq_terms[lang]
                                                ),
                                                'faq_url_language_detected': lang,
                                                'faq_found_by': 'nav_link'
                                            })
                                            return result
                        except:
                            continue
                except:
                    continue
            
            # Try common FAQ URL patterns with multilingual support
            faq_paths_by_lang = {
                'en': ['/faq', '/faqs', '/f-a-q', '/f-a-q-s', '/frequently-asked-questions'],
                'es': ['/preguntas-frecuentes', '/preguntas_frecuentes', '/pf', '/dudas'],
                'fr': ['/questions-frequentes', '/questions_frequentes', '/faq', '/foire-aux-questions'],
                'it': ['/domande-frequenti', '/domande_frequenti', '/faq', '/richieste'],
                'de': ['/haeufige-fragen', '/haeufige_fragen', '/faq', '/fragen'],
                'pt': ['/perguntas-frequentes', '/perguntas_frequentes', '/faq', '/duvidas']
            }
            
            for lang, paths in faq_paths_by_lang.items():
                for path in paths:
                    faq_url = urljoin(base_url, path)
                    if self._validate_faq_url_enhanced(faq_url):
                        result.update({
                            'faq_page_url': faq_url,
                            'faq_location': 'dedicated_page',
                            'faq_url_contains_faq': True,
                            'faq_url_language_detected': lang,
                            'faq_found_by': 'common_path'
                        })
                        return result
            
            # If still no FAQ found, check if current page has FAQ content
            if self._page_has_faq_content_enhanced():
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
    
    def _validate_faq_url_enhanced(self, url: str) -> bool:
        """Enhanced FAQ URL validation."""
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
            time.sleep(2)  # Allow for dynamic content to load
            
            return self._page_has_faq_content_enhanced()
            
        except Exception as e:
            logger.warning(f"Error validating FAQ URL {url}: {str(e)}")
            return False
    
    def _page_has_faq_content_enhanced(self) -> bool:
        """Enhanced FAQ content detection."""
        try:
            # Check page title for FAQ terms
            title = self.normalize_text(self.page.title())
            for lang, terms in self.faq_terms.items():
                for term in terms:
                    if self.normalize_text(term) in title:
                        return True
            
            # Check headings for FAQ terms
            headings = self.page.evaluate("""() => {
                return Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
                    .map(el => el.textContent.trim());
            }""")
            
            for heading in headings:
                normalized_heading = self.normalize_text(heading)
                for lang, terms in self.faq_terms.items():
                    for term in terms:
                        if self.normalize_text(term) in normalized_heading:
                            return True
            
            # Check for common FAQ structures
            faq_selectors = [
                "[class*='faq']", "[id*='faq']",
                "[class*='question']", "[id*='question']",
                "[class*='answer']", "[id*='answer']",
                ".faq-section", "#faq-section",
                ".faq-container", "#faq-container"
            ]
            
            for selector in faq_selectors:
                try:
                    if self.page.locator(selector).count() > 0:
                        return True
                except:
                    continue
            
            # Check for question-answer patterns
            questions = self.page.locator("h2, h3, h4, h5, h6, dt, [role='heading'], [class*='question']")
            for i in range(min(20, questions.count())):  # Check first 20 headings
                try:
                    text = questions.nth(i).text_content()
                    if text and ('?' in text or 
                               any(q in text.lower() for q in ['what', 'how', 'why', 'when', 'where', 'who', 'which'])):
                        return True
                except:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error checking FAQ content: {str(e)}")
            return False


def analyze_hotel_website_enhanced(url: str, hotel_name: str = '') -> Dict:
    """Analyze a hotel website for Q-SEO compliance with enhanced detection."""
    with QSEOAnalyzerEnhanced() as analyzer:
        return analyzer.analyze_url(url, hotel_name)


def analyze_urls_from_file_enhanced(input_file: str, output_file: str = None, max_urls: int = None) -> pd.DataFrame:
    """Analyze multiple URLs from a file with enhanced detection."""
    # Read input file
    if input_file.endswith('.xlsx'):
        df = pd.read_excel(input_file)
    else:
        df = pd.read_csv(input_file)
    
    # Ensure required columns exist
    if 'URL' not in df.columns:
        raise ValueError("Input file must contain a 'URL' column")
    
    if 'hotel_name' not in df.columns:
        df['hotel_name'] = ''
    
    # Initialize results
    results = []
    
    # Process each URL
    with QSEOAnalyzerEnhanced() as analyzer:
        urls_to_process = df.head(max_urls) if max_urls else df
        
        for _, row in urls_to_process.iterrows():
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
                    output_path = output_file or f'qseo_analysis_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
                    pd.DataFrame(results).to_excel(output_path, index=False)
                    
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
    
    parser = argparse.ArgumentParser(description='Enhanced Q-SEO Analyzer')
    parser.add_argument('url', nargs='?', help='URL to analyze')
    parser.add_argument('--hotel', help='Hotel name')
    parser.add_argument('--input', help='Input file with URLs (Excel or CSV)')
    parser.add_argument('--output', help='Output file for results (Excel)')
    parser.add_argument('--max-urls', type=int, help='Maximum number of URLs to process')
    
    args = parser.parse_args()
    
    if args.input:
        # Process multiple URLs from file
        results = analyze_urls_from_file_enhanced(args.input, args.output, args.max_urls)
        print(f"\nAnalysis complete. Results saved to {args.output or 'qseo_analysis_results_*.xlsx'}")
    elif args.url:
        # Process single URL
        result = analyze_hotel_website_enhanced(args.url, args.hotel or '')
        print("\nAnalysis Results:")
        for key, value in result.items():
            print(f"{key}: {value}")
    else:
        print("Please provide either a URL or an input file with --input")
        parser.print_help()
