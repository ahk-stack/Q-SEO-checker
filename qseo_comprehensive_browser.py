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
        logging.FileHandler('qseo_comprehensive.log')
    ]
)
logger = logging.getLogger(__name__)

class ComprehensiveQSEOBrowser:
    def __init__(self, headless: bool = True, timeout: int = 30000):
        """Initialize the Comprehensive Q-SEO Browser."""
        self.headless = headless
        self.timeout = timeout
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=headless)
        self.context = self.browser.new_context(viewport={'width': 1920, 'height': 1080})
        self.page = self.context.new_page()
        
        # Configure user agent
        self.page.set_extra_http_headers({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Multilingual dictionaries
        self.faq_terms = {
            'en': ['faq', 'faqs', 'f.a.q', 'f.a.q.s', 'frequently asked questions', 'common questions', 'help', 'support'],
            'es': ['preguntas frecuentes', 'preguntas-frecuentes', 'preguntas', 'dudas frecuentes', 'ayuda', 'soporte'],
            'fr': ['questions fréquentes', 'questions-frequentes', 'questions', 'faq', 'foire aux questions', 'aide', 'support'],
            'it': ['domande frequenti', 'domande-frequenti', 'domande', 'faq', 'richieste comuni', 'aiuto', 'supporto'],
            'de': ['häufige fragen', 'haeufige-fragen', 'häufige fragen und antworten', 'faq', 'hilfe', 'support'],
            'pt': ['perguntas frequentes', 'perguntas-frequentes', 'faq', 'dúvidas frequentes', 'ajuda', 'suporte']
        }
        
        self.official_terms = {
            'en': ['official', 'officially'],
            'es': ['oficial', 'oficialmente'],
            'fr': ['officiel', 'officiellement'],
            'it': ['ufficiale', 'ufficialmente'],
            'de': ['offiziell', 'offiziell'],
            'pt': ['oficial', 'oficialmente']
        }
        
        # Watermark text
        self.watermark_text = "Dynamic FAQ for hotels powered by Quicktext"
    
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
        text = unicodedata.normalize('NFKD', text.lower())
        text = text.encode('ascii', 'ignore').decode('ascii')
        text = ' '.join(text.split())
        return text
    
    def comprehensive_browse_and_analyze(self, url: str, hotel_name: str = '') -> Dict:
        """Comprehensively browse and analyze a website for Q-SEO compliance."""
        logger.info(f"Starting comprehensive analysis of: {url}")
        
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
                'pages_visited': [],
                'analysis_notes': []
            }
            
            # Step 1: Load the main page
            try:
                self.page.goto(url, timeout=self.timeout)
                time.sleep(3)
                result['pages_visited'].append(self.page.url)
            except Exception as e:
                result['error'] = f"Error loading main page: {str(e)}"
                logger.error(f"Error loading main page {url}: {str(e)}")
                return result
            
            # Step 2: Analyze main page
            main_page_analysis = self._analyze_current_page()
            result.update(main_page_analysis)
            
            # Step 3: Check if main page has FAQ content
            if self._page_has_faq_content():
                result.update({
                    'faq_page_url': self.page.url,
                    'faq_location': 'homepage',
                    'faq_found_by': 'main_page_content'
                })
                result['analysis_notes'].append("FAQ found on main page")
            else:
                # Step 4: Comprehensive search for FAQ pages
                faq_search_result = self._comprehensive_faq_search(url)
                if faq_search_result['faq_page_url']:
                    result.update(faq_search_result)
                    # Step 5: Analyze the FAQ page if found
                    try:
                        self.page.goto(faq_search_result['faq_page_url'], timeout=self.timeout)
                        time.sleep(2)
                        result['pages_visited'].append(self.page.url)
                        faq_page_analysis = self._analyze_current_page()
                        result.update({f'faq_{k}': v for k, v in faq_page_analysis.items()})
                    except Exception as e:
                        result['analysis_notes'].append(f"Error analyzing FAQ page: {str(e)}")
                else:
                    result['analysis_notes'].append("No FAQ page found after comprehensive search")
            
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
    
    def _analyze_current_page(self) -> Dict:
        """Analyze the current page."""
        try:
            # Quicktext script detection
            has_quicktext = self._detect_quicktext_script()
            
            # Watermark detection
            has_watermark = self._detect_watermark()
            
            # Heading analysis
            headings = self._analyze_headings()
            
            # Title validation
            title_analysis = self._validate_title_format()
            
            # Footer FAQ check
            faq_in_footer = self._check_footer_faq()
            
            return {
                'has_quicktext_script': has_quicktext,
                'has_watermark': has_watermark,
                **headings,
                **title_analysis,
                'faq_in_footer': faq_in_footer
            }
            
        except Exception as e:
            logger.warning(f"Error analyzing current page: {str(e)}")
            return {}
    
    def _detect_quicktext_script(self) -> bool:
        """Detect Quicktext script."""
        try:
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
            
            quicktext_selectors = [
                "[class*='quicktext']", "[id*='quicktext']",
                "[class*='qt-']", "[id*='qt-']",
                "[data-qt]", "[data-quicktext]"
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
    
    def _detect_watermark(self) -> bool:
        """Detect Quicktext watermark."""
        try:
            page_text = self.page.text_content('body').lower()
            if self.watermark_text.lower() in page_text:
                return True
            
            # Check specific elements
            elements_to_check = [
                ".qt-watermark", "#qt-watermark",
                ".quicktext-watermark", "#quicktext-watermark",
                "footer", ".footer", "#footer"
            ]
            
            for selector in elements_to_check:
                try:
                    elements = self.page.locator(selector)
                    for i in range(min(elements.count(), 5)):
                        element_text = elements.nth(i).text_content().lower()
                        if self.watermark_text.lower() in element_text:
                            return True
                except:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error detecting watermark: {str(e)}")
            return False
    
    def _analyze_headings(self) -> Dict:
        """Analyze heading tags."""
        try:
            headings = self.page.evaluate("""() => {
                const headings = [];
                for (let level = 1; level <= 6; level++) {
                    const elements = Array.from(document.querySelectorAll(`h${level}`));
                    elements.forEach(el => {
                        headings.push({
                            level: level,
                            text: el.textContent.trim(),
                            tagName: el.tagName.toLowerCase()
                        });
                    });
                }
                return headings;
            }""")
            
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
            
            for h in headings:
                level = h['level']
                text = h['text']
                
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
                
                if level >= 2 and '?' in text:
                    result['faq_question_count'] += 1
                    if level == 2:
                        result['has_h2_questions'] = True
            
            result['has_h1'] = result['h1_count'] > 0
            
            return result
            
        except Exception as e:
            logger.warning(f"Error analyzing headings: {str(e)}")
            return {
                'h1_count': 0, 'h1_text': '', 'has_h1': False,
                'h2_count': 0, 'h2_text': '', 'h3_count': 0, 'h3_text': '',
                'h4_count': 0, 'h4_text': '', 'h5_count': 0, 'h5_text': '',
                'h6_count': 0, 'h6_text': '', 'has_h2_questions': False,
                'faq_question_count': 0
            }
    
    def _validate_title_format(self) -> Dict:
        """Validate title format."""
        try:
            title = self.page.title()
            normalized_title = self.normalize_text(title)
            
            # Check for FAQ terms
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
            
            # Check for official terms
            has_official = False
            for lang, terms in self.official_terms.items():
                for term in terms:
                    if self.normalize_text(term) in normalized_title:
                        has_official = True
                        break
                if has_official:
                    break
            
            return {
                'title_actual': title,
                'title_has_faq': has_faq,
                'title_has_official': has_official,
                'title_faq_language': faq_language
            }
            
        except Exception as e:
            logger.warning(f"Error validating title format: {str(e)}")
            return {
                'title_actual': '',
                'title_has_faq': False,
                'title_has_official': False,
                'title_faq_language': None
            }
    
    def _check_footer_faq(self) -> bool:
        """Check footer for FAQ links."""
        try:
            footer_selectors = [
                'footer', '.footer', '#footer',
                'div.footer', 'footer.footer',
                'div[class*="footer"]', 'footer[class*="footer"]'
            ]
            
            for selector in footer_selectors:
                try:
                    footer = self.page.locator(selector).first
                    if footer.count() > 0:
                        for lang, terms in self.faq_terms.items():
                            for term in terms:
                                try:
                                    link = footer.get_by_role('link', name=re.compile(term, re.IGNORECASE))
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
    
    def _page_has_faq_content(self) -> bool:
        """Check if current page has FAQ content."""
        try:
            # Check title
            title = self.normalize_text(self.page.title())
            for lang, terms in self.faq_terms.items():
                for term in terms:
                    if self.normalize_text(term) in title:
                        return True
            
            # Check headings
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
            
            # Check for FAQ structures
            faq_selectors = [
                "[class*='faq']", "[id*='faq']",
                "[class*='question']", "[id*='question']",
                ".faq-section", "#faq-section"
            ]
            
            for selector in faq_selectors:
                try:
                    if self.page.locator(selector).count() > 0:
                        return True
                except:
                    continue
            
            # Check for question patterns
            questions = self.page.locator("h2, h3, h4, h5, h6, dt")
            for i in range(min(10, questions.count())):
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
    
    def _comprehensive_faq_search(self, base_url: str) -> Dict:
        """Comprehensive search for FAQ pages."""
        result = {
            'faq_page_url': None,
            'faq_location': 'not_found',
            'faq_url_contains_faq': False,
            'faq_url_language_detected': '',
            'faq_found_by': None
        }
        
        try:
            # Strategy 1: Check navigation menus
            nav_result = self._search_navigation_menus(base_url)
            if nav_result['faq_page_url']:
                return nav_result
            
            # Strategy 2: Check footer links
            footer_result = self._search_footer_links(base_url)
            if footer_result['faq_page_url']:
                return footer_result
            
            # Strategy 3: Try common FAQ URL patterns
            url_result = self._try_common_faq_urls(base_url)
            if url_result['faq_page_url']:
                return url_result
            
            # Strategy 4: Search for FAQ links in page content
            content_result = self._search_page_content_links(base_url)
            if content_result['faq_page_url']:
                return content_result
            
            return result
            
        except Exception as e:
            logger.warning(f"Error in comprehensive FAQ search: {str(e)}")
            return result
    
    def _search_navigation_menus(self, base_url: str) -> Dict:
        """Search navigation menus for FAQ links."""
        try:
            nav_selectors = [
                'nav a', '.nav a', '#nav a', '[role="navigation"] a',
                '.menu a', '#menu a', '.navigation a', '#navigation a',
                'header a', '.header a', '#header a',
                '.main-menu a', '#main-menu a', '.top-menu a'
            ]
            
            for nav_selector in nav_selectors:
                try:
                    nav_links = self.page.locator(nav_selector)
                    for i in range(min(30, nav_links.count())):
                        try:
                            link = nav_links.nth(i)
                            href = link.get_attribute('href')
                            text = link.text_content()
                            
                            if not href or not text:
                                continue
                            
                            # Check for FAQ terms
                            for lang, terms in self.faq_terms.items():
                                for term in terms:
                                    if self.normalize_text(term) in self.normalize_text(text):
                                        if not href.startswith(('http://', 'https://')):
                                            href = urljoin(base_url, href)
                                        
                                        if self._validate_faq_page(href):
                                            return {
                                                'faq_page_url': href,
                                                'faq_location': 'dedicated_page',
                                                'faq_url_contains_faq': any(
                                                    self.normalize_text(t) in self.normalize_text(href) 
                                                    for t in self.faq_terms[lang]
                                                ),
                                                'faq_url_language_detected': lang,
                                                'faq_found_by': 'navigation_menu'
                                            }
                        except:
                            continue
                except:
                    continue
            
            return {'faq_page_url': None}
            
        except Exception as e:
            logger.warning(f"Error searching navigation menus: {str(e)}")
            return {'faq_page_url': None}
    
    def _search_footer_links(self, base_url: str) -> Dict:
        """Search footer for FAQ links."""
        try:
            footer_selectors = [
                'footer', '.footer', '#footer',
                'div.footer', 'footer.footer',
                'div[class*="footer"]', 'footer[class*="footer"]'
            ]
            
            for selector in footer_selectors:
                try:
                    footer = self.page.locator(selector).first
                    if footer.count() > 0:
                        links = footer.locator('a')
                        for i in range(min(20, links.count())):
                            try:
                                link = links.nth(i)
                                href = link.get_attribute('href')
                                text = link.text_content()
                                
                                if not href or not text:
                                    continue
                                
                                for lang, terms in self.faq_terms.items():
                                    for term in terms:
                                        if self.normalize_text(term) in self.normalize_text(text):
                                            if not href.startswith(('http://', 'https://')):
                                                href = urljoin(base_url, href)
                                            
                                            if self._validate_faq_page(href):
                                                return {
                                                    'faq_page_url': href,
                                                    'faq_location': 'dedicated_page',
                                                    'faq_url_contains_faq': any(
                                                        self.normalize_text(t) in self.normalize_text(href) 
                                                        for t in self.faq_terms[lang]
                                                    ),
                                                    'faq_url_language_detected': lang,
                                                    'faq_found_by': 'footer_link'
                                                }
                            except:
                                continue
                except:
                    continue
            
            return {'faq_page_url': None}
            
        except Exception as e:
            logger.warning(f"Error searching footer links: {str(e)}")
            return {'faq_page_url': None}
    
    def _try_common_faq_urls(self, base_url: str) -> Dict:
        """Try common FAQ URL patterns."""
        try:
            faq_paths_by_lang = {
                'en': ['/faq', '/faqs', '/f-a-q', '/f-a-q-s', '/frequently-asked-questions', '/help', '/support'],
                'es': ['/preguntas-frecuentes', '/preguntas_frecuentes', '/pf', '/dudas', '/ayuda', '/soporte'],
                'fr': ['/questions-frequentes', '/questions_frequentes', '/faq', '/foire-aux-questions', '/aide'],
                'it': ['/domande-frequenti', '/domande_frequenti', '/faq', '/richieste', '/aiuto'],
                'de': ['/haeufige-fragen', '/haeufige_fragen', '/faq', '/fragen', '/hilfe'],
                'pt': ['/perguntas-frequentes', '/perguntas_frequentes', '/faq', '/duvidas', '/ajuda']
            }
            
            for lang, paths in faq_paths_by_lang.items():
                for path in paths:
                    faq_url = urljoin(base_url, path)
                    if self._validate_faq_page(faq_url):
                        return {
                            'faq_page_url': faq_url,
                            'faq_location': 'dedicated_page',
                            'faq_url_contains_faq': True,
                            'faq_url_language_detected': lang,
                            'faq_found_by': 'common_url_pattern'
                        }
            
            return {'faq_page_url': None}
            
        except Exception as e:
            logger.warning(f"Error trying common FAQ URLs: {str(e)}")
            return {'faq_page_url': None}
    
    def _search_page_content_links(self, base_url: str) -> Dict:
        """Search page content for FAQ links."""
        try:
            # Look for links in main content area
            content_selectors = [
                'main a', '.content a', '#content a',
                '.main-content a', '#main-content a',
                'article a', '.article a', '#article a'
            ]
            
            for selector in content_selectors:
                try:
                    links = self.page.locator(selector)
                    for i in range(min(20, links.count())):
                        try:
                            link = links.nth(i)
                            href = link.get_attribute('href')
                            text = link.text_content()
                            
                            if not href or not text:
                                continue
                            
                            for lang, terms in self.faq_terms.items():
                                for term in terms:
                                    if self.normalize_text(term) in self.normalize_text(text):
                                        if not href.startswith(('http://', 'https://')):
                                            href = urljoin(base_url, href)
                                        
                                        if self._validate_faq_page(href):
                                            return {
                                                'faq_page_url': href,
                                                'faq_location': 'dedicated_page',
                                                'faq_url_contains_faq': any(
                                                    self.normalize_text(t) in self.normalize_text(href) 
                                                    for t in self.faq_terms[lang]
                                                ),
                                                'faq_url_language_detected': lang,
                                                'faq_found_by': 'page_content_link'
                                            }
                        except:
                            continue
                except:
                    continue
            
            return {'faq_page_url': None}
            
        except Exception as e:
            logger.warning(f"Error searching page content links: {str(e)}")
            return {'faq_page_url': None}
    
    def _validate_faq_page(self, url: str) -> bool:
        """Validate if a URL is a valid FAQ page."""
        try:
            if not url or not url.startswith(('http://', 'https://')):
                return False
            
            # Check if URL is accessible
            response = self.page.request.get(url, timeout=8000)
            if response.status != 200:
                return False
            
            # Check if page has FAQ content
            self.page.goto(url, timeout=12000)
            time.sleep(2)
            
            return self._page_has_faq_content()
            
        except Exception as e:
            logger.warning(f"Error validating FAQ URL {url}: {str(e)}")
            return False


def analyze_website_comprehensive(url: str, hotel_name: str = '') -> Dict:
    """Analyze a website comprehensively for Q-SEO compliance."""
    with ComprehensiveQSEOBrowser() as browser:
        return browser.comprehensive_browse_and_analyze(url, hotel_name)


def analyze_excel_comprehensive(input_file: str, output_dir: str = None, max_urls: int = 10) -> pd.DataFrame:
    """Analyze URLs from Excel file with comprehensive browsing."""
    if output_dir is None:
        output_dir = os.path.expanduser("~/Downloads")
    
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"qseo_comprehensive_{timestamp}.xlsx")
    
    print(f"Comprehensive Q-SEO Analysis")
    print(f"Reading URLs from: {input_file}")
    print(f"Results will be saved to: {output_file}")
    print("=" * 80)
    
    try:
        df = pd.read_excel(input_file)
        
        url_column = next((col for col in df.columns if col.lower() == 'url'), None)
        if url_column is None:
            raise ValueError("No column named 'URL' found in the Excel file.")
        
        name_column = next((col for col in df.columns if 'name' in col.lower() and col.lower() != 'url'), None)
        
        results = []
        
        for idx, row in df.head(max_urls).iterrows():
            url = row[url_column]
            
            if not isinstance(url, str) or not url.startswith(('http://', 'https://')):
                print(f"Skipping invalid URL at row {idx + 2}: {url}")
                continue
            
            hotel_name = row[name_column] if name_column and name_column in row and pd.notna(row[name_column]) else ''
            
            print(f"\nAnalyzing {idx + 1}/{min(len(df), max_urls)}: {hotel_name or 'Unnamed Hotel'}")
            print(f"URL: {url}")
            
            try:
                result = analyze_website_comprehensive(url, str(hotel_name) if pd.notna(hotel_name) else '')
                
                result.update({
                    'original_row_index': idx,
                    **{f'original_{col}': row[col] for col in df.columns if col not in [url_column, name_column]}
                })
                
                results.append(result)
                
                # Print summary
                print(f"  - FAQ Found: {'Yes' if result.get('faq_page_url') else 'No'}")
                if result.get('faq_page_url'):
                    print(f"  - FAQ Location: {result.get('faq_location', 'Unknown')}")
                    print(f"  - FAQ URL: {result.get('faq_page_url')}")
                    if result.get('faq_url_language_detected'):
                        print(f"  - Language: {result.get('faq_url_language_detected')}")
                    print(f"  - Found by: {result.get('faq_found_by', 'Unknown')}")
                print(f"  - Pages Visited: {len(result.get('pages_visited', []))}")
                print(f"  - Questions Found: {result.get('faq_question_count', 0)}")
                print(f"  - H1: {result.get('h1_text', 'None')}")
                print(f"  - H2: {result.get('h2_text', 'None')}")
                print(f"  - H3: {result.get('h3_text', 'None')}")
                print(f"  - H5: {result.get('h5_text', 'None')}")
                print(f"  - Quicktext: {'Yes' if result.get('has_quicktext_script') else 'No'}")
                print(f"  - Watermark: {'Yes' if result.get('has_watermark') else 'No'}")
                
                # Save progress
                if results:
                    pd.DataFrame(results).to_excel(output_file, index=False)
                
            except Exception as e:
                error_msg = f"Error analyzing {url}: {str(e)}"
                print(f"  - {error_msg}")
                results.append({
                    'url': url,
                    'hotel_name': str(hotel_name) if pd.notna(hotel_name) else '',
                    'error': error_msg,
                    'timestamp': datetime.now().isoformat(),
                    'original_row_index': idx,
                    **{f'original_{col}': row[col] for col in df.columns if col not in [url_column, name_column]}
                })
        
        # Final save
        if results:
            result_df = pd.DataFrame(results)
            
            column_order = [
                'original_row_index', 'url', 'hotel_name', 'faq_page_url', 'faq_location',
                'faq_url_language_detected', 'faq_found_by', 'pages_visited',
                'title_actual', 'title_has_faq', 'title_has_official',
                'h1_count', 'h1_text', 'h2_count', 'h2_text', 'h3_count', 'h3_text',
                'h4_count', 'h4_text', 'h5_count', 'h5_text', 'h6_count', 'h6_text',
                'has_h2_questions', 'faq_question_count',
                'has_quicktext_script', 'has_watermark', 'faq_in_footer', 'faq_url_contains_faq',
                'analysis_notes', 'error', 'timestamp'
            ]
            
            remaining_columns = [col for col in result_df.columns if col not in column_order]
            final_columns = column_order + remaining_columns
            
            result_df = result_df[final_columns]
            result_df.to_excel(output_file, index=False)
            
            print("\n" + "=" * 80)
            print(f"Comprehensive Analysis Complete! Results saved to: {output_file}")
            
            print("\nComprehensive Summary Statistics:")
            print(f"- Total URLs analyzed: {len(results)}")
            print(f"- URLs with FAQ detected: {len([r for r in results if r.get('faq_page_url')])}")
            print(f"- URLs with FAQ on homepage: {len([r for r in results if r.get('faq_location') == 'homepage'])}")
            print(f"- URLs with dedicated FAQ page: {len([r for r in results if r.get('faq_location') == 'dedicated_page'])}")
            print(f"- URLs with FAQ in title: {len([r for r in results if r.get('title_has_faq')])}")
            print(f"- URLs with Quicktext script: {len([r for r in results if r.get('has_quicktext_script')])}")
            print(f"- URLs with watermark: {len([r for r in results if r.get('has_watermark')])}")
            
        else:
            print("\nNo valid URLs were analyzed.")
            
    except Exception as e:
        print(f"\nError processing the Excel file: {str(e)}")
        raise
    
    return pd.DataFrame(results)


if __name__ == "__main__":
    import argparse
    import os
    
    parser = argparse.ArgumentParser(description='Comprehensive Q-SEO Browser Analysis')
    parser.add_argument('--input', default=r'C:\Users\AkramHKIRI\Downloads\qseo_custom_analysis_20251223_115011.xlsx',
                       help='Path to input Excel file')
    parser.add_argument('--output-dir', help='Directory to save results (default: Downloads folder)')
    parser.add_argument('--max-urls', type=int, default=10, help='Maximum number of URLs to process (default: 10)')
    
    args = parser.parse_args()
    
    analyze_excel_comprehensive(
        input_file=args.input,
        output_dir=args.output_dir,
        max_urls=args.max_urls
    )
