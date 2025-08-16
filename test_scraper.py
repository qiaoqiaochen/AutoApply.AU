#!/usr/bin/env python3
"""
测试多网站抓取器
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.scraper.multi_scraper import MultiScraper
from src.utils.database import db
from loguru import logger

def test_scraper():
    """测试抓取器功能"""
    logger.info("开始测试多网站抓取器...")
    
    # 初始化抓取器
    scraper = MultiScraper()
    
    # 测试参数
    keywords = "Python Developer"
    location = "Sydney"
    sites = ['seek', 'indeed']  # 先测试这两个网站
    
    try:
        # 执行抓取
        logger.info(f"开始抓取: {keywords} in {location}")
        count = scraper.scrape_and_save(keywords, location, "", sites, max_pages=2)
        
        logger.info(f"抓取完成，共获取 {count} 个职位")
        
        # 检查数据库中的结果
        jobs = db.get_jobs(limit=10)
        logger.info(f"数据库中共有 {len(jobs)} 个职位")
        
        for job in jobs[:5]:  # 显示前5个职位
            logger.info(f"职位: {job['title']} - {job['company']} - {job['source']}")
            
    except Exception as e:
        logger.error(f"测试失败: {e}")
        return False
    
    return True

if __name__ == "__main__":
    test_scraper() 