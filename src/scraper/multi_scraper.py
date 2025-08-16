"""
Multi-site job scraper for AutoApply.AU
Supports Seek, Indeed, and other job sites
"""
import re
import time
import random
from urllib.parse import urljoin, urlparse, parse_qs, quote
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
from loguru import logger
from ..utils.config import config
from ..utils.database import db
import datetime


class MultiScraper:
    """Multi-site job scraper supporting Seek, Indeed, and other job sites"""
    
    def __init__(self):
        self.delay = config.get("scraper.delay_between_requests", 3)
        self.max_pages = config.get("scraper.max_pages", 5)
        self.user_agents = [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
        ]
        self.session = self._create_session()
        
        # Site configurations with updated selectors
        self.sites = {
            'seek': {
                'base_url': 'https://www.seek.com.au',
                'search_url': 'https://www.seek.com.au/jobs',
                'job_card_selector': '[data-testid="job-card"], ._1wkzzau0, article',
                'title_selector': 'h3[data-testid="job-card-title"], ._1wkzzau0 h3, h3 a',
                'company_selector': 'span[data-testid="job-card-company"], ._1wkzzau0 span, .company',
                'location_selector': 'span[data-testid="job-card-location"], ._1wkzzau0 span, .location',
                'salary_selector': 'span[data-testid="job-card-salary"], .salary',
                'date_selector': 'span[data-testid="job-card-date"], .date',
                'link_selector': 'a[data-testid="job-card-title"], h3 a, a[href*="/job/"]'
            },
            'indeed': {
                'base_url': 'https://au.indeed.com',
                'search_url': 'https://au.indeed.com/jobs',
                'job_card_selector': 'div[data-jk], .job_seen_beacon, .tapItem',
                'title_selector': 'h2.jobTitle span[title], .jobTitle a, h2 a',
                'company_selector': 'span[data-testid="company-name"], .companyName, .company',
                'location_selector': 'div[data-testid="text-location"], .companyLocation, .location',
                'salary_selector': 'div[data-testid="attribute_snippet_compensation"], .salary-snippet',
                'date_selector': 'span[data-testid="job-age"], .date, .job-age',
                'link_selector': 'h2.jobTitle a, .jobTitle a, a[href*="/viewjob"]'
            },
            'linkedin': {
                'base_url': 'https://www.linkedin.com',
                'search_url': 'https://www.linkedin.com/jobs/search',
                'job_card_selector': 'div.base-card, .job-search-card',
                'title_selector': 'h3.base-search-card__title, .job-search-card__title',
                'company_selector': 'h4.base-search-card__subtitle, .job-search-card__subtitle',
                'location_selector': 'span.job-search-card__location, .job-search-card__location',
                'salary_selector': 'span.job-search-card__salary-info, .job-search-card__salary',
                'date_selector': 'time.job-search-card__listdate, .job-search-card__date',
                'link_selector': 'a.base-card__full-link, .job-search-card__link'
            }
        }
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with realistic headers"""
        session = requests.Session()
        
        # Random user agent
        user_agent = random.choice(self.user_agents)
        
        session.headers.update({
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'DNT': '1',
            'Referer': 'https://www.google.com/'
        })
        
        # Add cookies to appear more human-like
        session.cookies.update({
            'CONSENT': 'YES+cb.20231231-07-p0.en+FX+{}'.format(random.randint(100, 999)),
            'NID': '511={}'.format(random.randint(100000000, 999999999))
        })
        
        return session
    
    def search_jobs(self, keywords: str, location: str = "", 
                   job_type: str = "", sites: List[str] = None, 
                   max_pages: Optional[int] = None) -> List[Dict[str, Any]]:
        """Search for jobs across multiple sites"""
        if sites is None:
            sites = ['seek', 'indeed']
        
        all_jobs = []
        max_pages = max_pages or self.max_pages
        
        logger.info(f"Searching for jobs: {keywords} in {location} across sites: {sites}")
        
        for site in sites:
            if site not in self.sites:
                logger.warning(f"Unknown site: {site}")
                continue
                
            try:
                site_jobs = self._search_site(site, keywords, location, job_type, max_pages)
                all_jobs.extend(site_jobs)
                logger.info(f"Scraped {len(site_jobs)} jobs from {site}")
                
                # Longer delay between sites
                time.sleep(self.delay + random.uniform(2, 4))
                
            except Exception as e:
                logger.error(f"Error scraping {site}: {e}")
                continue
        
        logger.info(f"Total jobs scraped: {len(all_jobs)}")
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
                    
            elif site == 'linkedin':
                params = {
                    'keywords': keywords,
                    'location': location,
                    'start': (page - 1) * 25
                }
            
            # Add random parameters to appear more human-like
            params['_'] = int(time.time() * 1000)
            
            # Make request with retry logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = self.session.get(
                        site_config['search_url'], 
                        params=params, 
                        timeout=30,
                        allow_redirects=True
                    )
                    
                    if response.status_code == 200:
                        break
                    elif response.status_code == 403:
                        logger.warning(f"403 Forbidden on {site}, attempt {attempt + 1}/{max_retries}")
                        if attempt < max_retries - 1:
                            time.sleep(random.uniform(5, 10))
                            # Rotate user agent
                            self.session.headers['User-Agent'] = random.choice(self.user_agents)
                            continue
                    else:
                        response.raise_for_status()
                        
                except requests.exceptions.RequestException as e:
                    if attempt < max_retries - 1:
                        logger.warning(f"Request failed on {site}, attempt {attempt + 1}/{max_retries}: {e}")
                        time.sleep(random.uniform(3, 7))
                        continue
                    else:
                        raise
            
            if response.status_code != 200:
                logger.error(f"Failed to get {site} page {page} after {max_retries} attempts")
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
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
    
    def parse_posted_date(self, posted_date_raw: str) -> str:
        """Parse relative posted date string to YYYY-MM-DD"""
        if not posted_date_raw:
            return ''
        posted_date_raw = posted_date_raw.lower().strip()
        today = datetime.date.today()
        if 'today' in posted_date_raw or 'just posted' in posted_date_raw:
            return today.strftime('%Y-%m-%d')
        if 'yesterday' in posted_date_raw:
            return (today - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
        m = re.match(r'(\d+)\s+day', posted_date_raw)
        if m:
            days = int(m.group(1))
            return (today - datetime.timedelta(days=days)).strftime('%Y-%m-%d')
        m = re.match(r'(\d+)\s+hour', posted_date_raw)
        if m:
            hours = int(m.group(1))
            dt = datetime.datetime.now() - datetime.timedelta(hours=hours)
            return dt.strftime('%Y-%m-%d')
        m = re.match(r'(\d+)\s+minute', posted_date_raw)
        if m:
            return today.strftime('%Y-%m-%d')
        # 直接是日期格式
        m = re.match(r'(\d{4}-\d{2}-\d{2})', posted_date_raw)
        if m:
            return m.group(1)
        # 其他情况直接返回原始
        return posted_date_raw

    def _extract_job_data_from_card(self, site: str, site_config: Dict, card) -> Optional[Dict[str, Any]]:
        """Extract job data from a job card element"""
        try:
            # Extract basic job information with multiple selector fallbacks
            title = self._extract_text_with_selectors(card, site_config['title_selector'])
            company = self._extract_text_with_selectors(card, site_config['company_selector'])
            location = self._extract_text_with_selectors(card, site_config['location_selector'])
            
            # Extract job URL
            job_url = self._extract_url_with_selectors(card, site_config['link_selector'], site_config['base_url'])
            
            # Extract job ID
            job_id = self._extract_job_id(site, job_url)
            
            # Extract salary and date
            salary = self._extract_text_with_selectors(card, site_config['salary_selector'])
            posted_date_raw = self._extract_text_with_selectors(card, site_config['date_selector'])
            posted_date = self.parse_posted_date(posted_date_raw)
            
            # Extract keywords
            keywords = self._extract_keywords(title, company)
            
            # Basic validation
            if not title or not company:
                return None
            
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
            elif site == 'linkedin':
                # LinkedIn job IDs are in the URL path
                parsed = urlparse(url)
                path_parts = parsed.path.split('/')
                for part in path_parts:
                    if part.isdigit():
                        return part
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
            'data scientist', 'machine learning', 'ai', 'cloud', 'api',
            'typescript', 'vue', 'angular', 'php', 'ruby', 'go', 'rust',
            'microservices', 'rest', 'graphql', 'redis', 'elasticsearch',
            'jenkins', 'terraform', 'ansible', 'linux', 'windows', 'macos'
        ]
        
        text = f"{title} {company}".lower()
        
        for keyword in it_keywords:
            if keyword in text:
                keywords.append(keyword)
        
        return keywords
    
    def get_job_details(self, job_url: str, source: str = 'seek') -> Optional[Dict[str, Any]]:
        """Get detailed job information from job page"""
        try:
            response = self.session.get(job_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract job description based on site
            description = ""
            requirements = ""
            
            if source == 'seek':
                description_elem = soup.find('div', {'data-testid': 'job-description'})
                description = description_elem.get_text(strip=True) if description_elem else ""
                
                requirements_elem = soup.find('div', {'data-testid': 'job-requirements'})
                requirements = requirements_elem.get_text(strip=True) if requirements_elem else ""
                
            elif source == 'indeed':
                description_elem = soup.find('div', {'id': 'jobDescriptionText'})
                description = description_elem.get_text(strip=True) if description_elem else ""
                
            elif source == 'linkedin':
                description_elem = soup.find('div', {'class': 'show-more-less-html'})
                description = description_elem.get_text(strip=True) if description_elem else ""
            
            # If no specific requirements section, try to extract from description
            if not requirements and description:
                requirements = self._extract_requirements_from_description(description)
            
            return {
                'description': description,
                'requirements': requirements
            }
            
        except Exception as e:
            logger.error(f"Error getting job details from {source}: {e}")
            return None
    
    def _extract_requirements_from_description(self, description: str) -> str:
        """Extract requirements section from job description"""
        # Common requirement section headers
        requirement_headers = [
            'requirements:', 'qualifications:', 'skills:', 'experience:',
            'what you need:', 'what we\'re looking for:', 'essential:',
            'desired:', 'preferred:', 'must have:', 'should have:',
            'key requirements:', 'minimum requirements:', 'required:'
        ]
        
        lines = description.split('\n')
        requirements_lines = []
        in_requirements = False
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Check if we're entering a requirements section
            if any(header in line_lower for header in requirement_headers):
                in_requirements = True
                continue
            
            # Check if we're leaving requirements section (new major section)
            if in_requirements and line.strip() and line[0].isupper() and len(line.strip()) < 50:
                if not any(header in line_lower for header in requirement_headers):
                    break
            
            if in_requirements and line.strip():
                requirements_lines.append(line.strip())
        
        return '\n'.join(requirements_lines)
    
    def scrape_and_save(self, keywords: str, location: str = "", 
                       job_type: str = "", sites: List[str] = None,
                       max_pages: Optional[int] = None) -> int:
        """Scrape jobs and save to database"""
        jobs = self.search_jobs(keywords, location, job_type, sites, max_pages)
        
        saved_count = 0
        for job in jobs:
            try:
                # Check if job already exists
                existing = db.execute(
                    "SELECT id FROM jobs WHERE job_id = ? AND source = ?",
                    (job['job_id'], job['source'])
                ).fetchone()
                
                if not existing:
                    # Get detailed job information
                    details = self.get_job_details(job['url'], job['source'])
                    if details:
                        job.update(details)
                    
                    # Save to database
                    db.execute("""
                        INSERT INTO jobs (
                            job_id, title, company, location, salary, job_type,
                            url, posted_date, keywords, description, requirements, source
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        job['job_id'], job['title'], job['company'], job['location'],
                        job['salary'], job['job_type'], job['url'], job['posted_date'],
                        ','.join(job['keywords']), job['description'], job['requirements'],
                        job['source']
                    ))
                    db.commit()
                    saved_count += 1
                    
                    # Delay between detailed scraping
                    time.sleep(random.uniform(0.5, 1.0))
                    
            except Exception as e:
                logger.error(f"Error saving job {job.get('job_id', 'unknown')}: {e}")
                continue
        
        logger.info(f"Saved {saved_count} new jobs to database")
        return saved_count 