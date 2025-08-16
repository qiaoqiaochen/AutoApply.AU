#!/usr/bin/env python3
"""
AutoApply.AU 使用示例
演示如何使用各个模块
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.scraper.seek_scraper import scraper
from src.generator.ai_generator import ai_generator
from src.profile.user_profile import user_profile
from src.utils.database import db
from src.utils.export import exporter
from src.utils.config import config


def example_scraping():
    """示例：职位抓取"""
    print("=== 职位抓取示例 ===")
    
    # 抓取 Python 开发职位
    keywords = "python developer"
    location = "Sydney"
    
    print(f"正在抓取 {keywords} 职位在 {location}...")
    
    try:
        count = scraper.scrape_and_save(keywords, location, max_pages=2)
        print(f"成功抓取 {count} 个职位")
        
        # 显示抓取的职位
        jobs = db.get_jobs(limit=5)
        for job in jobs:
            print(f"- {job['title']} at {job['company']}")
            
    except Exception as e:
        print(f"抓取失败: {e}")


def example_profile_management():
    """示例：用户信息管理"""
    print("\n=== 用户信息管理示例 ===")
    
    # 设置个人信息
    personal_info = {
        "name": "张三",
        "email": "zhangsan@example.com",
        "phone": "+61 4XX XXX XXX",
        "location": "Sydney, NSW",
        "linkedin": "https://linkedin.com/in/zhangsan"
    }
    user_profile.update_personal_info(personal_info)
    
    # 添加技能
    user_profile.add_skill("programming_languages", "Python")
    user_profile.add_skill("programming_languages", "JavaScript")
    user_profile.add_skill("frameworks", "React")
    user_profile.add_skill("frameworks", "Django")
    user_profile.add_skill("databases", "PostgreSQL")
    
    # 添加工作经验
    experience = {
        "title": "Software Developer",
        "company": "Tech Company",
        "duration": "2022-2023",
        "description": "Developed web applications using Python and React",
        "achievements": [
            "Improved application performance by 30%",
            "Led a team of 3 developers",
            "Implemented CI/CD pipeline"
        ],
        "technologies": ["Python", "React", "PostgreSQL", "AWS"]
    }
    user_profile.add_experience(experience)
    
    # 添加项目
    project = {
        "name": "E-commerce Platform",
        "description": "Full-stack e-commerce application with payment integration",
        "technologies": ["React", "Node.js", "MongoDB", "Stripe"],
        "github": "https://github.com/zhangsan/ecommerce",
        "key_features": [
            "User authentication and authorization",
            "Product catalog and search",
            "Shopping cart and checkout",
            "Payment processing with Stripe"
        ]
    }
    user_profile.add_project(project)
    
    print("用户信息已设置")


def example_generation():
    """示例：生成申请材料"""
    print("\n=== 申请材料生成示例 ===")
    
    # 获取一个职位
    jobs = db.get_jobs(limit=1)
    if not jobs:
        print("没有可用的职位，请先运行抓取示例")
        return
    
    job = jobs[0]
    print(f"为职位生成申请材料: {job['title']} at {job['company']}")
    
    try:
        # 生成求职信
        cover_letter = ai_generator.generate_cover_letter(job, user_profile.profile)
        print("求职信生成成功")
        
        # 生成简历片段
        resume_snippet = ai_generator.generate_resume_snippet(job, user_profile.profile)
        print("简历片段生成成功")
        
        # 保存到数据库
        db.save_application(job['id'], cover_letter, resume_snippet)
        print("申请材料已保存到数据库")
        
        # 导出为文档
        docx_path = exporter.export_to_docx(job, cover_letter, resume_snippet, user_profile.profile)
        if docx_path:
            print(f"文档已导出到: {docx_path}")
        
        # 显示生成的内容摘要
        print(f"\n求职信长度: {len(cover_letter)} 字符")
        print(f"简历片段长度: {len(resume_snippet)} 字符")
        
    except Exception as e:
        print(f"生成失败: {e}")


def example_search():
    """示例：职位搜索"""
    print("\n=== 职位搜索示例 ===")
    
    # 搜索 Python 相关职位
    keywords = "python"
    jobs = db.search_jobs(keywords)
    
    print(f"找到 {len(jobs)} 个 Python 相关职位:")
    for job in jobs[:3]:  # 只显示前3个
        print(f"- {job['title']} at {job['company']} ({job['location']})")


def example_profile_validation():
    """示例：用户信息验证"""
    print("\n=== 用户信息验证示例 ===")
    
    issues = user_profile.validate_profile()
    if issues:
        print("发现以下问题:")
        for issue in issues:
            print(f"- {issue}")
    else:
        print("用户信息完整")


def main():
    """主函数"""
    print("AutoApply.AU 使用示例")
    print("=" * 50)
    
    # 检查配置
    api_key = config.get("openai.api_key")
    if not api_key or api_key == "your-openai-api-key-here":
        print("请先在 config/config.json 中设置 OpenAI API Key")
        return
    
    # 运行示例
    example_profile_management()
    example_scraping()
    example_search()
    example_generation()
    example_profile_validation()
    
    print("\n示例运行完成！")


if __name__ == "__main__":
    main() 