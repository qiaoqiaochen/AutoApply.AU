"""
Seek.com.au job scraper for AutoApply.AU
"""
import re
import time
import random
from urllib.parse import urljoin, urlparse, parse_qs
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
from loguru import logger
from ..utils.config import config
from ..utils.database import db


class SeekScraper:
    """Scraper for Seek.com.au job listings"""
    
    def __init__(self):
        self.base_url = config.get("scraper.base_url", "https://www.seek.com.au")
        self.search_url = config.get("scraper.search_url", "https://www.seek.com.au/jobs")
        self.delay = config.get("scraper.delay_between_requests", 2)
        self.max_pages = config.get("scraper.max_pages", 10)
        self.user_agent = config.get("scraper.user_agent")
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with headers"""
        session = requests.Session()
        session.headers.update({
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        return session
    
    def search_jobs(self, keywords: str, location: str = "", 
                   job_type: str = "", max_pages: Optional[int] = None) -> List[Dict[str, Any]]:
        """Search for jobs with given criteria"""
        jobs = []
        max_pages = max_pages or self.max_pages
        
        logger.info(f"Searching for jobs: {keywords} in {location}")
        
        for page in range(1, max_pages + 1):
            try:
                page_jobs = self._scrape_job_listings(keywords, location, job_type, page)
                if not page_jobs:
                    logger.info(f"No more jobs found on page {page}")
                    break
                
                jobs.extend(page_jobs)
                logger.info(f"Scraped {len(page_jobs)} jobs from page {page}")
                
                # Random delay to avoid being blocked
                time.sleep(self.delay + random.uniform(0.5, 1.5))
                
            except Exception as e:
                logger.error(f"Error scraping page {page}: {e}")
                break
        
        logger.info(f"Total jobs scraped: {len(jobs)}")
        return jobs
    
    def _scrape_job_listings(self, keywords: str, location: str, 
                           job_type: str, page: int) -> List[Dict[str, Any]]:
        """Scrape job listings from a specific page"""
        try:
            # Build search URL
            params = {
                'keywords': keywords,
                'location': location,
                'page': page
            }
            
            if job_type:
                params['jobType'] = job_type
            
            response = self.session.get(self.search_url, params=params, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            job_cards = soup.find_all('article', {'data-testid': 'job-card'})
            
            jobs = []
            for card in job_cards:
                job_data = self._extract_job_data(card)
                if job_data:
                    jobs.append(job_data)
            
            return jobs
            
        except Exception as e:
            logger.error(f"Error scraping job listings: {e}")
            return []
    
    def _extract_job_data(self, card) -> Optional[Dict[str, Any]]:
        """Extract job data from a job card element"""
        try:
            # Extract basic job information
            title_elem = card.find('h3', {'data-testid': 'job-card-title'})
            title = title_elem.get_text(strip=True) if title_elem else ""
            
            company_elem = card.find('span', {'data-testid': 'job-card-company'})
            company = company_elem.get_text(strip=True) if company_elem else ""
            
            location_elem = card.find('span', {'data-testid': 'job-card-location'})
            location = location_elem.get_text(strip=True) if location_elem else ""
            
            # Extract job URL
            link_elem = card.find('a', {'data-testid': 'job-card-title'})
            job_url = ""
            if link_elem and link_elem.get('href'):
                job_url = urljoin(self.base_url, link_elem['href'])
            
            # Extract job ID from URL
            job_id = self._extract_job_id(job_url)
            
            # Extract salary and job type
            salary_elem = card.find('span', {'data-testid': 'job-card-salary'})
            salary = salary_elem.get_text(strip=True) if salary_elem else ""
            
            job_type_elem = card.find('span', {'data-testid': 'job-card-type'})
            job_type = job_type_elem.get_text(strip=True) if job_type_elem else ""
            
            # Extract posted date
            date_elem = card.find('span', {'data-testid': 'job-card-date'})
            posted_date = date_elem.get_text(strip=True) if date_elem else ""
            
            # Extract keywords from title and company
            keywords = self._extract_keywords(title, company)
            
            job_data = {
                'job_id': job_id,
                'title': title,
                'company': company,
                'location': location,
                'salary': salary,
                'job_type': job_type,
                'url': job_url,
                'posted_date': posted_date,
                'keywords': keywords,
                'description': "",  # Will be filled by detailed scraping
                'requirements': ""  # Will be filled by detailed scraping
            }
            
            return job_data
            
        except Exception as e:
            logger.error(f"Error extracting job data: {e}")
            return None
    
    def _extract_job_id(self, url: str) -> str:
        """Extract job ID from Seek URL"""
        try:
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
            'data scientist', 'machine learning', 'ai', 'cloud', 'api'
        ]
        
        text = f"{title} {company}".lower()
        
        for keyword in it_keywords:
            if keyword in text:
                keywords.append(keyword)
        
        return keywords
    
    def get_job_details(self, job_url: str) -> Optional[Dict[str, Any]]:
        """Get detailed job information from job page"""
        try:
            response = self.session.get(job_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract job description
            description_elem = soup.find('div', {'data-testid': 'job-description'})
            description = description_elem.get_text(strip=True) if description_elem else ""
            
            # Extract requirements
            requirements_elem = soup.find('div', {'data-testid': 'job-requirements'})
            requirements = requirements_elem.get_text(strip=True) if requirements_elem else ""
            
            # If no specific requirements section, try to extract from description
            if not requirements and description:
                requirements = self._extract_requirements_from_description(description)
            
            return {
                'description': description,
                'requirements': requirements
            }
            
        except Exception as e:
            logger.error(f"Error getting job details: {e}")
            return None
    
    def _extract_requirements_from_description(self, description: str) -> str:
        """Extract requirements section from job description"""
        # Common requirement section headers
        requirement_headers = [
            'requirements:', 'qualifications:', 'skills:', 'experience:',
            'what you need:', 'what we\'re looking for:', 'essential:',
            'desired:', 'preferred:', 'must have:', 'should have:'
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
                       job_type: str = "", max_pages: Optional[int] = None) -> int:
        """Scrape jobs and save to database"""
        jobs = self.search_jobs(keywords, location, job_type, max_pages)
        
        saved_count = 0
        for job in jobs:
            # Get detailed job information
            if job.get('url'):
                details = self.get_job_details(job['url'])
                if details:
                    job.update(details)
                
                # Add delay between detailed requests
                time.sleep(1 + random.uniform(0.5, 1.0))
            
            # Save to database
            if db.insert_job(job):
                saved_count += 1
        
        logger.info(f"Saved {saved_count} jobs to database")
        return saved_count


# Global scraper instance
scraper = SeekScraper() 