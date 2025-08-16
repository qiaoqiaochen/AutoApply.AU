#!/usr/bin/env python3
"""
测试Selenium抓取器
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.scraper.selenium_scraper import SeleniumScraper
from src.utils.database import db
from loguru import logger

def test_selenium_scraper():
    """测试Selenium抓取器"""
    print("=" * 60)
    print("测试Selenium抓取器")
    print("=" * 60)
    
    # 初始化抓取器（非无头模式，可以看到浏览器）
    scraper = SeleniumScraper(headless=False)
    
    # 测试参数
    keywords = "developer"  # 使用更通用的关键词
    location = "Sydney"
    sites = ['seek']  # 先测试一个网站
    
    try:
        # 执行抓取
        logger.info(f"开始抓取: {keywords} in {location}")
        count = scraper.scrape_and_save(keywords, location, "", sites, max_pages=1)
        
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
    test_selenium_scraper() 