"""
Selenium-based job scraper for AutoApply.AU
Uses real browser to bypass anti-bot detection
"""
import re
import time
import random
from urllib.parse import urljoin, urlparse, parse_qs, quote
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from loguru import logger
from ..utils.config import config
from ..utils.database import db


class SeleniumScraper:
    """Selenium-based job scraper supporting Seek, Indeed, and other job sites"""
    
    def __init__(self, headless: bool = True):
        self.delay = config.get("scraper.delay_between_requests", 3)
        self.max_pages = config.get("scraper.max_pages", 5)
        self.headless = headless
        self.driver = None
        
        # Site configurations
        self.sites = {
            'seek': {
                'base_url': 'https://www.seek.com.au',
                'search_url': 'https://www.seek.com.au/jobs',
                'job_card_selector': '[data-testid="job-card"], article, .job-card, div[class*="job"], div[class*="card"]',
                'title_selector': 'h3[data-testid="job-card-title"], h3 a, .job-title, h2 a, a[href*="/job/"], h3, h2, [aria-label]',
                'company_selector': 'span[data-testid="job-card-company"], .company, .employer, span[class*="company"], div[class*="company"], [data-automation*="company"], [data-automation*="employer"]',
                'location_selector': 'span[data-testid="job-card-location"], .location, span[class*="location"], div[class*="location"], [data-automation*="location"]',
                'salary_selector': 'span[data-testid="job-card-salary"], .salary, span[class*="salary"], div[class*="salary"]',
                'date_selector': 'span[data-testid="job-card-date"], .date, span[class*="date"], div[class*="date"]',
                'link_selector': 'a[data-testid="job-card-title"], h3 a, a[href*="/job/"], a[href*="seek.com.au"]'
            },
            'indeed': {
                'base_url': 'https://au.indeed.com',
                'search_url': 'https://au.indeed.com/jobs',
                'job_card_selector': 'div[data-jk], .job_seen_beacon, .tapItem',
                'title_selector': 'h2.jobTitle span[title], .jobTitle a, h2 a',
                'company_selector': 'span[data-testid="company-name"], .companyName',
                'location_selector': 'div[data-testid="text-location"], .companyLocation',
                'salary_selector': 'div[data-testid="attribute_snippet_compensation"], .salary-snippet',
                'date_selector': 'span[data-testid="job-age"], .date',
                'link_selector': 'h2.jobTitle a, .jobTitle a, a[href*="/viewjob"]'
            }
        }
    
    def _setup_driver(self):
        """Setup Chrome driver with anti-detection options"""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument("--headless")
        
        # Anti-detection options
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Random window size
        width = random.randint(1200, 1920)
        height = random.randint(800, 1080)
        chrome_options.add_argument(f"--window-size={width},{height}")
        
        # User agent
        user_agents = [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        chrome_options.add_argument(f"--user-agent={random.choice(user_agents)}")
        
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Execute script to remove webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Chrome driver setup complete")
            
        except Exception as e:
            logger.error(f"Failed to setup Chrome driver: {e}")
            raise
    
    def _teardown_driver(self):
        """Close the browser driver"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def search_jobs(self, keywords: str, location: str = "", 
                   job_type: str = "", sites: List[str] = None, 
                   max_pages: Optional[int] = None) -> List[Dict[str, Any]]:
        """Search for jobs across multiple sites"""
        if sites is None:
            sites = ['seek', 'indeed']
        
        all_jobs = []
        max_pages = max_pages or self.max_pages
        
        try:
            self._setup_driver()
            logger.info(f"Searching for jobs: {keywords} in {location} across sites: {sites}")
            
            for site in sites:
                if site not in self.sites:
                    logger.warning(f"Unknown site: {site}")
                    continue
                    
                try:
                    site_jobs = self._search_site(site, keywords, location, job_type, max_pages)
                    all_jobs.extend(site_jobs)
                    logger.info(f"Scraped {len(site_jobs)} jobs from {site}")
                    
                    # Delay between sites
                    time.sleep(self.delay + random.uniform(2, 4))
                    
                except Exception as e:
                    logger.error(f"Error scraping {site}: {e}")
                    continue
            
            logger.info(f"Total jobs scraped: {len(all_jobs)}")
            
        finally:
            self._teardown_driver()
        
        return all_jobs
    
    def _search_site(self, site: str, keywords: str, location: str, 
                    job_type: str, max_pages: int) -> List[Dict[str, Any]]:
        """Search jobs from a specific site"""
        site_config = self.sites[site]
        jobs = []
        
        for page in range(1, max_pages + 1):
            try:
                page_jobs = self._scrape_site_page(site, site_config, keywords, location, job_type, page)
                if not page_jobs:
                    logger.info(f"No more jobs found on {site} page {page}")
                    break
                
                jobs.extend(page_jobs)
                logger.info(f"Scraped {len(page_jobs)} jobs from {site} page {page}")
                
                # Random delay to avoid being blocked
                time.sleep(self.delay + random.uniform(1, 3))
                
            except Exception as e:
                logger.error(f"Error scraping {site} page {page}: {e}")
                break
        
        return jobs
    
    def _scrape_site_page(self, site: str, site_config: Dict, keywords: str, 
                         location: str, job_type: str, page: int) -> List[Dict[str, Any]]:
        """Scrape job listings from a specific page of a site"""
        try:
            # Build search URL based on site
            if site == 'seek':
                params = {
                    'keywords': keywords,
                    'location': location,
                    'page': page
                }
                if job_type:
                    params['jobType'] = job_type
                    
            elif site == 'indeed':
                params = {
                    'q': keywords,
                    'l': location,
                    'start': (page - 1) * 10
                }
                if job_type:
                    params['jt'] = job_type
            
            # Build URL with parameters
            url = site_config['search_url']
            if params:
                param_str = '&'.join([f"{k}={quote(str(v))}" for k, v in params.items()])
                url = f"{url}?{param_str}"
            
            logger.info(f"Navigating to: {url}")
            
            # Navigate to the page
            self.driver.get(url)
            
            # Wait for page to load
            time.sleep(random.uniform(2, 4))
            
            # 添加页面滚动，确保所有内容都加载
            logger.info("开始滚动页面加载所有内容...")
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            # Wait for job cards to appear
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, site_config['job_card_selector'].split(',')[0]))
                )
            except:
                logger.warning(f"Timeout waiting for job cards on {site}")
            
            # 额外等待，确保JS渲染完成
            time.sleep(3)
            
            # Get page source and parse with BeautifulSoup
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Try multiple selectors for job cards
            job_cards = []
            for selector in site_config['job_card_selector'].split(', '):
                cards = soup.select(selector.strip())
                if cards:
                    job_cards = cards
                    logger.info(f"Found {len(cards)} job cards on {site} using selector: {selector}")
                    break
            
            jobs = []
            for card in job_cards:
                job_data = self._extract_job_data_from_card(site, site_config, card)
                if job_data:
                    job_data['source'] = site
                    jobs.append(job_data)
            
            return jobs
            
        except Exception as e:
            logger.error(f"Error scraping {site} page {page}: {e}")
            return []
    
    def _extract_job_data_from_card(self, site: str, site_config: Dict, card) -> Optional[Dict[str, Any]]:
        """Extract job data from a job card element"""
        try:
            # 调试：打印卡片HTML结构
            logger.info(f"=== 调试 {site} 职位卡片 ===")
            logger.info(f"卡片HTML: {card.prettify()[:1000]}...")
            
            # Extract basic job information with multiple selector fallbacks
            title = self._extract_text_with_selectors(card, site_config['title_selector'])
            company = self._extract_text_with_selectors(card, site_config['company_selector'])
            location = self._extract_text_with_selectors(card, site_config['location_selector'])
            
            # 智能提取：如果常规选择器失败，尝试其他方法
            if not company:
                company = self._extract_company_smart(card, site)
            if not location:
                location = self._extract_location_smart(card, site)
            
            # 调试：打印提取结果
            logger.info(f"提取结果 - 标题: '{title}' | 公司: '{company}' | 地点: '{location}'")
            
            # Extract job URL
            job_url = self._extract_url_with_selectors(card, site_config['link_selector'], site_config['base_url'])
            logger.info(f"提取结果 - URL: '{job_url}'")
            
            # Extract job ID
            job_id = self._extract_job_id(site, job_url)
            
            # Extract salary and date
            salary = self._extract_text_with_selectors(card, site_config['salary_selector'])
            posted_date = self._extract_text_with_selectors(card, site_config['date_selector'])
            
            # Extract keywords
            keywords = self._extract_keywords(title, company)
            
            # Basic validation - 放宽验证条件，只要有标题就接受
            if not title:
                logger.warning(f"数据验证失败 - 标题为空: title='{title}'")
                return None
            
            # 如果没有公司信息，使用默认值
            if not company:
                company = "Unknown Company"
                logger.info(f"使用默认公司名称: {company}")
            
            job_data = {
                'job_id': job_id,
                'title': title,
                'company': company,
                'location': location,
                'salary': salary,
                'job_type': "",  # Will be extracted from description
                'url': job_url,
                'posted_date': posted_date,
                'keywords': keywords,
                'description': "",  # Will be filled by detailed scraping
                'requirements': ""  # Will be filled by detailed scraping
            }
            
            logger.info(f"成功提取职位: {title} at {company}")
            return job_data
            
        except Exception as e:
            logger.error(f"Error extracting job data from {site}: {e}")
            return None
    
    def _extract_text_with_selectors(self, element, selectors: str) -> str:
        """Extract text using multiple selectors"""
        for selector in selectors.split(', '):
            try:
                elem = element.select_one(selector.strip())
                if elem:
                    text = elem.get_text(strip=True)
                    if text:
                        return text
            except Exception:
                continue
        return ""
    
    def _extract_url_with_selectors(self, element, selectors: str, base_url: str) -> str:
        """Extract URL using multiple selectors"""
        for selector in selectors.split(', '):
            try:
                elem = element.select_one(selector.strip())
                if elem and elem.get('href'):
                    href = elem['href']
                    if href.startswith('/'):
                        return urljoin(base_url, href)
                    elif href.startswith('http'):
                        return href
            except Exception:
                continue
        return ""
    
    def _extract_job_id(self, site: str, url: str) -> str:
        """Extract job ID from URL based on site"""
        try:
            if site == 'seek':
                parsed = urlparse(url)
                path_parts = parsed.path.split('/')
                for part in path_parts:
                    if part.isdigit():
                        return part
            elif site == 'indeed':
                # Indeed job IDs are in the URL as 'jk' parameter
                parsed = urlparse(url)
                query_params = parse_qs(parsed.query)
                return query_params.get('jk', [''])[0]
            return ""
        except Exception:
            return ""
    
    def _extract_keywords(self, title: str, company: str) -> List[str]:
        """Extract relevant keywords from job title and company"""
        keywords = []
        
        # Common IT keywords
        it_keywords = [
            'python', 'javascript', 'java', 'react', 'node.js', 'aws', 'azure',
            'docker', 'kubernetes', 'sql', 'mongodb', 'postgresql', 'git',
            'agile', 'scrum', 'devops', 'full stack', 'frontend', 'backend',
            'software engineer', 'developer', 'programmer', 'architect',
            'data scientist', 'machine learning', 'ai', 'cloud', 'api'
        ]
        
        text = f"{title} {company}".lower()
        
        for keyword in it_keywords:
            if keyword in text:
                keywords.append(keyword)
        
        return keywords
    
    def scrape_and_save(self, keywords: str, location: str = "", 
                       job_type: str = "", sites: List[str] = None,
                       max_pages: Optional[int] = None) -> int:
        """Scrape jobs and save to database"""
        from src.utils.database import DatabaseManager
        
        jobs = self.search_jobs(keywords, location, job_type, sites, max_pages)
        db = DatabaseManager()
        
        saved_count = 0
        for job in jobs:
            try:
                # Add source to job data
                job['source'] = job.get('source', 'seek')
                
                # Save to database using DatabaseManager
                if db.insert_job(job):
                    saved_count += 1
                    
            except Exception as e:
                logger.error(f"Error saving job {job.get('job_id', 'unknown')}: {e}")
                continue
        
        logger.info(f"Saved {saved_count} new jobs to database")
        return saved_count 

    def _extract_company_smart(self, card, site: str) -> str:
        """智能提取公司信息"""
        try:
            # 方法1: 从aria-label中提取（如果包含公司信息）
            aria_label = card.get('aria-label', '')
            if aria_label and ' at ' in aria_label:
                # 格式可能是 "Job Title at Company Name"
                parts = aria_label.split(' at ')
                if len(parts) > 1:
                    return parts[1].strip()
            
            # 方法2: 查找包含公司相关关键词的元素
            company_keywords = ['company', 'employer', 'organization', 'business']
            for keyword in company_keywords:
                elements = card.find_all(attrs={'data-automation': lambda x: x and keyword in x.lower()})
                for elem in elements:
                    text = elem.get_text(strip=True)
                    if text and len(text) > 2:
                        return text
            
            # 方法3: 查找特定的class名称
            for elem in card.find_all(class_=lambda x: x and any(kw in x.lower() for kw in company_keywords)):
                text = elem.get_text(strip=True)
                if text and len(text) > 2:
                    return text
            
            # 方法4: 从职位标题中提取（如果包含公司信息）
            title_elem = card.find('h3') or card.find('h2')
            if title_elem:
                title_text = title_elem.get_text(strip=True)
                if ' at ' in title_text:
                    parts = title_text.split(' at ')
                    if len(parts) > 1:
                        return parts[1].strip()
            
            return ""
            
        except Exception as e:
            logger.error(f"Error in smart company extraction: {e}")
            return ""
    
    def _extract_location_smart(self, card, site: str) -> str:
        """智能提取地点信息"""
        try:
            # 方法1: 查找包含地点相关关键词的元素
            location_keywords = ['location', 'place', 'city', 'state', 'area']
            for keyword in location_keywords:
                elements = card.find_all(attrs={'data-automation': lambda x: x and keyword in x.lower()})
                for elem in elements:
                    text = elem.get_text(strip=True)
                    if text and len(text) > 2:
                        return text
            
            # 方法2: 查找特定的class名称
            for elem in card.find_all(class_=lambda x: x and any(kw in x.lower() for kw in location_keywords)):
                text = elem.get_text(strip=True)
                if text and len(text) > 2:
                    return text
            
            # 方法3: 从aria-label中提取地点信息
            aria_label = card.get('aria-label', '')
            if aria_label and ('Sydney' in aria_label or 'Melbourne' in aria_label or 'Brisbane' in aria_label):
                # 简单的地点提取
                locations = ['Sydney', 'Melbourne', 'Brisbane', 'Perth', 'Adelaide', 'Canberra', 'Darwin', 'Hobart']
                for location in locations:
                    if location in aria_label:
                        return location
            
            return ""
            
        except Exception as e:
            logger.error(f"Error in smart location extraction: {e}")
            return "" 