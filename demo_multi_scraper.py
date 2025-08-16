#!/usr/bin/env python3
"""
AutoApply.AU 多网站抓取器演示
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

def demo_multi_scraper():
    """演示多网站抓取功能"""
    print("=" * 60)
    print("AutoApply.AU 多网站抓取器演示")
    print("=" * 60)
    
    # 初始化抓取器
    scraper = MultiScraper()
    
    # 演示参数
    keywords = input("请输入搜索关键词 (默认: Python Developer): ").strip() or "Python Developer"
    location = input("请输入地点 (默认: Sydney): ").strip() or "Sydney"
    
    print("\n可选择的网站:")
    print("1. Seek.com.au (澳大利亚最大求职网站)")
    print("2. Indeed (全球知名求职平台)")
    print("3. LinkedIn (专业社交网络)")
    
    site_choice = input("请选择要抓取的网站 (1,2,3 或 all，默认: 1,2): ").strip() or "1,2"
    
    if site_choice.lower() == "all":
        sites = ['seek', 'indeed', 'linkedin']
    else:
        site_map = {'1': 'seek', '2': 'indeed', '3': 'linkedin'}
        sites = [site_map.get(choice.strip(), 'seek') for choice in site_choice.split(',')]
    
    max_pages = int(input("请输入每个网站最大抓取页数 (默认: 2): ").strip() or "2")
    
    print(f"\n开始抓取: {keywords} in {location}")
    print(f"选择的网站: {', '.join(sites)}")
    print(f"最大页数: {max_pages}")
    print("-" * 60)
    
    try:
        # 执行抓取
        count = scraper.scrape_and_save(keywords, location, "", sites, max_pages)
        
        print(f"\n✅ 抓取完成！")
        print(f"📊 共获取 {count} 个新职位")
        
        # 显示抓取结果
        jobs = db.get_jobs(limit=10)
        print(f"\n📋 数据库中共有 {len(jobs)} 个职位")
        
        if jobs:
            print("\n最新抓取的职位:")
            print("-" * 60)
            for i, job in enumerate(jobs[:5], 1):
                source_icon = {
                    'seek': '🌐',
                    'indeed': '🔍', 
                    'linkedin': '💼'
                }.get(job['source'], '📄')
                
                print(f"{i}. {source_icon} {job['title']}")
                print(f"   公司: {job['company']}")
                print(f"   地点: {job['location']}")
                print(f"   来源: {job['source']}")
                print()
        
        # 统计各网站职位数量
        print("📈 各网站职位统计:")
        print("-" * 30)
        site_counts = {}
        for job in jobs:
            site = job['source']
            site_counts[site] = site_counts.get(site, 0) + 1
        
        for site, count in site_counts.items():
            site_name = {
                'seek': 'Seek.com.au',
                'indeed': 'Indeed',
                'linkedin': 'LinkedIn'
            }.get(site, site)
            print(f"{site_name}: {count} 个职位")
        
        print("\n🎉 演示完成！")
        print("💡 提示: 访问 http://localhost:5000 查看Web界面")
        
    except Exception as e:
        print(f"\n❌ 抓取失败: {e}")
        logger.error(f"演示失败: {e}")
        return False
    
    return True

if __name__ == "__main__":
    demo_multi_scraper() 