#!/usr/bin/env python3
"""
简单测试抓取器
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import requests
from bs4 import BeautifulSoup
from loguru import logger

def test_simple_request():
    """测试简单的网络请求"""
    print("=" * 50)
    print("测试网络连接和基本抓取")
    print("=" * 50)
    
    # 测试 Seek
    print("\n1. 测试 Seek.com.au")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        # 使用更简单的搜索
        url = "https://www.seek.com.au/jobs"
        params = {
            'keywords': 'developer',
            'location': 'Sydney'
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 尝试多种选择器
            selectors = [
                'article',
                '[data-testid="job-card"]',
                '.job-card',
                '.search-result',
                'div[class*="job"]',
                'div[class*="card"]'
            ]
            
            for selector in selectors:
                elements = soup.select(selector)
                if elements:
                    print(f"找到 {len(elements)} 个元素使用选择器: {selector}")
                    if len(elements) > 0:
                        # 显示第一个元素的内容
                        first_element = elements[0]
                        print(f"第一个元素内容: {first_element.get_text()[:200]}...")
                        break
            else:
                print("未找到职位卡片，显示页面标题:")
                title = soup.find('title')
                if title:
                    print(f"页面标题: {title.get_text()}")
                
                # 保存页面内容用于调试
                with open('debug_seek.html', 'w', encoding='utf-8') as f:
                    f.write(response.text)
                print("页面内容已保存到 debug_seek.html")
        else:
            print(f"请求失败: {response.status_code}")
            
    except Exception as e:
        print(f"Seek 测试失败: {e}")
    
    # 测试 Indeed
    print("\n2. 测试 Indeed")
    try:
        url = "https://au.indeed.com/jobs"
        params = {
            'q': 'developer',
            'l': 'Sydney'
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 尝试多种选择器
            selectors = [
                'div[data-jk]',
                '.job_seen_beacon',
                '.tapItem',
                '.job-card',
                'div[class*="job"]'
            ]
            
            for selector in selectors:
                elements = soup.select(selector)
                if elements:
                    print(f"找到 {len(elements)} 个元素使用选择器: {selector}")
                    if len(elements) > 0:
                        first_element = elements[0]
                        print(f"第一个元素内容: {first_element.get_text()[:200]}...")
                        break
            else:
                print("未找到职位卡片，显示页面标题:")
                title = soup.find('title')
                if title:
                    print(f"页面标题: {title.get_text()}")
                
                # 保存页面内容用于调试
                with open('debug_indeed.html', 'w', encoding='utf-8') as f:
                    f.write(response.text)
                print("页面内容已保存到 debug_indeed.html")
        else:
            print(f"请求失败: {response.status_code}")
            
    except Exception as e:
        print(f"Indeed 测试失败: {e}")
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)

if __name__ == "__main__":
    test_simple_request() 