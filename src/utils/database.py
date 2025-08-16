"""
Database utilities for AutoApply.AU
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from loguru import logger
from .config import config


class DatabaseManager:
    """SQLite database manager for job data"""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path or config.get("database.path", "data/jobs.db"))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create jobs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS jobs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_id TEXT,
                        title TEXT NOT NULL,
                        company TEXT NOT NULL,
                        location TEXT,
                        salary TEXT,
                        job_type TEXT,
                        description TEXT,
                        requirements TEXT,
                        url TEXT,
                        posted_date TEXT,
                        scraped_date TEXT,
                        keywords TEXT,
                        source TEXT DEFAULT 'seek',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(job_id, source)
                    )
                """)
                
                # Create applications table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS applications (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_id INTEGER,
                        cover_letter TEXT,
                        resume_snippet TEXT,
                        generated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        status TEXT DEFAULT 'draft',
                        FOREIGN KEY (job_id) REFERENCES jobs (id)
                    )
                """)
                
                # Create search_history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS search_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        keywords TEXT,
                        location TEXT,
                        results_count INTEGER,
                        search_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                conn.commit()
                logger.info(f"Database initialized: {self.db_path}")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
    
    def insert_job(self, job_data: Dict[str, Any]) -> bool:
        """Insert a new job into the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT OR REPLACE INTO jobs (
                        job_id, title, company, location, salary, job_type,
                        description, requirements, url, posted_date, scraped_date, keywords, source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    job_data.get('job_id'),
                    job_data.get('title'),
                    job_data.get('company'),
                    job_data.get('location'),
                    job_data.get('salary'),
                    job_data.get('job_type'),
                    job_data.get('description'),
                    job_data.get('requirements'),
                    job_data.get('url'),
                    job_data.get('posted_date'),
                    datetime.now().isoformat(),
                    json.dumps(job_data.get('keywords', [])),
                    job_data.get('source', 'seek')
                ))
                
                conn.commit()
                logger.info(f"Job inserted: {job_data.get('title')}")
                return True
                
        except Exception as e:
            logger.error(f"Error inserting job: {e}")
            return False
    
    def get_jobs(self, limit: int = 100, offset: int = 0, 
                 keywords: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get jobs from database with optional filtering"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = "SELECT * FROM jobs"
                params = []
                
                if keywords:
                    query += " WHERE title LIKE ? OR description LIKE ? OR company LIKE ?"
                    keyword_pattern = f"%{keywords}%"
                    params.extend([keyword_pattern, keyword_pattern, keyword_pattern])
                
                query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                jobs = []
                for row in rows:
                    job = dict(row)
                    job['keywords'] = json.loads(job.get('keywords', '[]'))
                    jobs.append(job)
                
                return jobs
                
        except Exception as e:
            logger.error(f"Error getting jobs: {e}")
            return []
    
    def get_job_by_id(self, job_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific job by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
                row = cursor.fetchone()
                
                if row:
                    job = dict(row)
                    job['keywords'] = json.loads(job.get('keywords', '[]'))
                    return job
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting job by ID: {e}")
            return None
    
    def save_application(self, job_id: int, cover_letter: str, 
                        resume_snippet: str) -> bool:
        """Save generated application materials"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT OR REPLACE INTO applications (
                        job_id, cover_letter, resume_snippet
                    ) VALUES (?, ?, ?)
                """, (job_id, cover_letter, resume_snippet))
                
                conn.commit()
                logger.info(f"Application saved for job ID: {job_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error saving application: {e}")
            return False
    
    def get_application(self, job_id: int) -> Optional[Dict[str, Any]]:
        """Get application materials for a job"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT * FROM applications WHERE job_id = ?
                """, (job_id,))
                
                row = cursor.fetchone()
                return dict(row) if row else None
                
        except Exception as e:
            logger.error(f"Error getting application: {e}")
            return None
    
    def search_jobs(self, keywords: str, location: str = "") -> List[Dict[str, Any]]:
        """Search jobs by keywords and location"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = """
                    SELECT * FROM jobs 
                    WHERE (title LIKE ? OR description LIKE ? OR company LIKE ?)
                """
                params = [f"%{keywords}%", f"%{keywords}%", f"%{keywords}%"]
                
                if location:
                    query += " AND location LIKE ?"
                    params.append(f"%{location}%")
                
                query += " ORDER BY created_at DESC"
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                jobs = []
                for row in rows:
                    job = dict(row)
                    job['keywords'] = json.loads(job.get('keywords', '[]'))
                    jobs.append(job)
                
                # Save search history
                cursor.execute("""
                    INSERT INTO search_history (keywords, location, results_count)
                    VALUES (?, ?, ?)
                """, (keywords, location, len(jobs)))
                conn.commit()
                
                return jobs
                
        except Exception as e:
            logger.error(f"Error searching jobs: {e}")
            return []
    
    def get_job_count(self) -> int:
        """Get total number of jobs in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM jobs")
                return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Error getting job count: {e}")
            return 0

    def get_ade_jobs(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get Adelaide IT jobs from the last 24 hours (优先用 posted_date 判断)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                keywords = [
                    'IT', 'Information Technology', 'Developer', 'Engineer', 'Data', 'Web', 'Software', 'Python', 'Java', 'Frontend', 'Backend', 'Full Stack', 'DevOps', 'Cloud', 'AI', 'ML', 'Machine Learning', 'Analyst', 'Programmer',
                    'data analyst', 'IT help desk', 'helpdesk', 'support engineer', 'support analyst', 'desktop support', 'service desk', 'technical support', '技术', '开发', '数据', '工程', '分析', '运维', '前端', '后端'
                ]
                keyword_conditions = ' OR '.join([
                    f"title LIKE '%{kw}%' OR description LIKE '%{kw}%' OR keywords LIKE '%{kw}%'" for kw in keywords
                ])
                # 只选取24小时内的岗位，优先用 posted_date 判断
                query = f"""
                    SELECT * FROM jobs
                    WHERE (
                        location LIKE '%Adelaide%' OR location LIKE '%南澳%'
                    )
                    AND (
                        {keyword_conditions}
                    )
                    AND (
                        (
                            posted_date IS NOT NULL AND posted_date != '' AND 
                            (strftime('%s', posted_date) >= strftime('%s', 'now', '-1 day'))
                        )
                        OR
                        (
                            (posted_date IS NULL OR posted_date = '') AND created_at >= datetime('now', '-1 day')
                        )
                    )
                    ORDER BY COALESCE(posted_date, created_at) DESC
                    LIMIT ? OFFSET ?
                """
                cursor.execute(query, (limit, offset))
                rows = cursor.fetchall()
                jobs = []
                for row in rows:
                    job = dict(row)
                    job['keywords'] = json.loads(job.get('keywords', '[]'))
                    # 格式化 posted_date
                    if job.get('posted_date'):
                        try:
                            # 尝试转为 YYYY-MM-DD 格式
                            dt = job['posted_date']
                            if 'T' in dt:
                                dt = dt.split('T')[0]
                            job['posted_date'] = dt
                        except Exception:
                            pass
                    jobs.append(job)
                return jobs
        except Exception as e:
            logger.error(f"Error getting Adelaide IT jobs: {e}")
            return []

    def clean_old_jobs(self, days: int = 5) -> int:
        """Delete jobs older than N days (default 5) by created_at"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM jobs WHERE created_at < datetime('now', ?)", (f'-{days} day',))
                deleted = cursor.rowcount
                conn.commit()
                logger.info(f"Deleted {deleted} old jobs (>{days} days)")
                return deleted
        except Exception as e:
            logger.error(f"Error cleaning old jobs: {e}")
            return 0


# Global database instance
db = DatabaseManager() 