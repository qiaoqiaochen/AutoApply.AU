#!/usr/bin/env python3
"""
使用模拟数据的演示脚本
"""
import sys
import os
from pathlib import Path
import json
from datetime import datetime

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.database import db
from loguru import logger

def create_mock_jobs():
    """创建模拟职位数据"""
    mock_jobs = [
        {
            'job_id': 'seek_001',
            'title': 'Senior Python Developer',
            'company': 'TechCorp Australia',
            'location': 'Sydney, NSW',
            'salary': '$120,000 - $150,000',
            'job_type': 'Full-time',
            'url': 'https://www.seek.com.au/job/001',
            'posted_date': '2 days ago',
            'keywords': ['python', 'developer', 'senior'],
            'description': 'We are looking for a Senior Python Developer to join our growing team...',
            'requirements': '5+ years Python experience, Django/Flask, AWS, Docker',
            'source': 'seek'
        },
        {
            'job_id': 'seek_002',
            'title': 'React Frontend Developer',
            'company': 'Digital Solutions Pty Ltd',
            'location': 'Melbourne, VIC',
            'salary': '$90,000 - $110,000',
            'job_type': 'Full-time',
            'url': 'https://www.seek.com.au/job/002',
            'posted_date': '1 day ago',
            'keywords': ['react', 'frontend', 'javascript'],
            'description': 'Join our frontend team to build amazing user experiences...',
            'requirements': '3+ years React experience, TypeScript, CSS3',
            'source': 'seek'
        },
        {
            'job_id': 'indeed_001',
            'title': 'DevOps Engineer',
            'company': 'CloudTech Solutions',
            'location': 'Brisbane, QLD',
            'salary': '$100,000 - $130,000',
            'job_type': 'Full-time',
            'url': 'https://au.indeed.com/viewjob?jk=001',
            'posted_date': '3 days ago',
            'keywords': ['devops', 'aws', 'docker', 'kubernetes'],
            'description': 'We need a DevOps engineer to manage our cloud infrastructure...',
            'requirements': 'AWS, Docker, Kubernetes, CI/CD, Linux',
            'source': 'indeed'
        },
        {
            'job_id': 'indeed_002',
            'title': 'Data Scientist',
            'company': 'Analytics Australia',
            'location': 'Perth, WA',
            'salary': '$110,000 - $140,000',
            'job_type': 'Full-time',
            'url': 'https://au.indeed.com/viewjob?jk=002',
            'posted_date': '1 week ago',
            'keywords': ['data scientist', 'machine learning', 'python'],
            'description': 'Join our data science team to build ML models...',
            'requirements': 'Python, TensorFlow, SQL, Statistics degree',
            'source': 'indeed'
        },
        {
            'job_id': 'linkedin_001',
            'title': 'Full Stack Developer',
            'company': 'StartupXYZ',
            'location': 'Adelaide, SA',
            'salary': '$80,000 - $100,000',
            'job_type': 'Full-time',
            'url': 'https://www.linkedin.com/jobs/view/001',
            'posted_date': '5 days ago',
            'keywords': ['full stack', 'javascript', 'node.js', 'react'],
            'description': 'Early-stage startup looking for a full stack developer...',
            'requirements': 'JavaScript, Node.js, React, MongoDB, AWS',
            'source': 'linkedin'
        }
    ]
    
    return mock_jobs

def demo_with_mock_data():
    """使用模拟数据演示功能"""
    print("=" * 60)
    print("AutoApply.AU 模拟数据演示")
    print("=" * 60)
    
    # 创建模拟职位数据
    mock_jobs = create_mock_jobs()
    
    print(f"\n📊 创建了 {len(mock_jobs)} 个模拟职位")
    
    # 保存到数据库
    saved_count = 0
    for job in mock_jobs:
        try:
            # 使用数据库管理器的insert_job方法
            success = db.insert_job(job)
            if success:
                saved_count += 1
                
        except Exception as e:
            logger.error(f"保存职位失败: {e}")
    
    print(f"✅ 成功保存 {saved_count} 个新职位到数据库")
    
    # 显示保存的职位
    jobs = db.get_jobs(limit=10)
    print(f"\n📋 数据库中共有 {len(jobs)} 个职位")
    
    if jobs:
        print("\n最新职位列表:")
        print("-" * 60)
        for i, job in enumerate(jobs, 1):
            source_icon = {
                'seek': '🌐',
                'indeed': '🔍', 
                'linkedin': '💼'
            }.get(job['source'], '📄')
            
            print(f"{i}. {source_icon} {job['title']}")
            print(f"   公司: {job['company']}")
            print(f"   地点: {job['location']}")
            print(f"   薪资: {job['salary']}")
            print(f"   来源: {job['source']}")
            print()
    
    # 按来源统计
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
    print("💡 提示:")
    print("   1. 访问 http://localhost:5000/jobs 查看职位列表")
    print("   2. 访问 http://localhost:5000/dashboard 查看统计信息")
    print("   3. 可以尝试生成申请材料和导出功能")
    
    return True

if __name__ == "__main__":
    demo_with_mock_data() 