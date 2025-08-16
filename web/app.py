#!/usr/bin/env python3
"""
AutoApply.AU Web Application
Flask-based web interface for job scraping and application generation
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from flask_socketio import SocketIO, emit
import json
from datetime import datetime
from loguru import logger

from src.scraper.multi_scraper import MultiScraper
from src.scraper.selenium_scraper import SeleniumScraper
from src.generator.ai_generator import ai_generator
from src.profile.user_profile import user_profile
from src.utils.database import db
from src.utils.export import exporter
from src.utils.config import config


app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'  # 在生产环境中应该使用环境变量
socketio = SocketIO(app, cors_allowed_origins="*")

# 初始化多网站抓取器
multi_scraper = MultiScraper()
selenium_scraper = SeleniumScraper(headless=True)

# 配置日志
logger.add("logs/web.log", rotation="10 MB", retention="7 days")


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    """仪表板"""
    job_count = db.get_job_count()
    profile_summary = user_profile.get_profile_summary()
    recent_jobs = db.get_jobs(limit=5)
    
    return render_template('dashboard.html', 
                         job_count=job_count,
                         profile_summary=profile_summary,
                         recent_jobs=recent_jobs)


@app.route('/jobs')
def jobs():
    """职位列表页面"""
    page = request.args.get('page', 1, type=int)
    keywords = request.args.get('keywords', '')
    location = request.args.get('location', '')
    
    limit = 20
    offset = (page - 1) * limit
    
    if keywords or location:
        jobs = db.search_jobs(keywords, location)
    else:
        jobs = db.get_jobs(limit=limit, offset=offset)
    
    return render_template('jobs.html', 
                         jobs=jobs, 
                         page=page, 
                         keywords=keywords, 
                         location=location)


@app.route('/adejob')
def adejob():
    """Adelaide 24小时IT岗位页面"""
    page = request.args.get('page', 1, type=int)
    limit = 20
    offset = (page - 1) * limit
    jobs = db.get_ade_jobs(limit=limit, offset=offset)
    return render_template('adejob.html', jobs=jobs, page=page)


@app.route('/job/<int:job_id>')
def job_detail(job_id):
    """职位详情页面"""
    job = db.get_job_by_id(job_id)
    if not job:
        flash('职位不存在', 'error')
        return redirect(url_for('jobs'))
    
    # 检查是否已有申请材料
    application = db.get_application(job_id)
    
    return render_template('job_detail.html', 
                         job=job, 
                         application=application)


@app.route('/scrape', methods=['GET', 'POST'])
def scrape_jobs():
    """职位抓取页面"""
    if request.method == 'POST':
        data = request.get_json()
        keywords = data.get('keywords', '')
        location = data.get('location', '')
        job_type = data.get('job_type', '')
        max_pages = data.get('max_pages', 5)
        
        if not keywords:
            return jsonify({'success': False, 'message': '请输入搜索关键词'})
        
        try:
            # 获取要抓取的网站列表
            sites = data.get('sites', ['seek', 'indeed'])
            
            # 选择抓取器（优先使用Selenium）
            use_selenium = data.get('use_selenium', True)
            
            if use_selenium:
                # 使用Selenium抓取器
                count = selenium_scraper.scrape_and_save(keywords, location, job_type, sites, max_pages)
            else:
                # 使用传统抓取器
                count = multi_scraper.scrape_and_save(keywords, location, job_type, sites, max_pages)
            
            return jsonify({
                'success': True, 
                'message': f'成功抓取 {count} 个职位',
                'count': count
            })
        except Exception as e:
            logger.error(f"抓取失败: {e}")
            return jsonify({'success': False, 'message': f'抓取失败: {str(e)}'})
    
    return render_template('scrape.html')


@app.route('/generate/<int:job_id>', methods=['POST'])
def generate_application(job_id):
    """生成申请材料"""
    job = db.get_job_by_id(job_id)
    if not job:
        return jsonify({'success': False, 'message': '职位不存在'})
    
    try:
        # 生成求职信
        cover_letter = ai_generator.generate_cover_letter(job, user_profile.profile)
        
        # 生成简历片段
        resume_snippet = ai_generator.generate_resume_snippet(job, user_profile.profile)
        
        # 保存到数据库
        db.save_application(job_id, cover_letter, resume_snippet)
        
        return jsonify({
            'success': True,
            'message': '申请材料生成成功',
            'cover_letter': cover_letter,
            'resume_snippet': resume_snippet
        })
    except Exception as e:
        logger.error(f"生成失败: {e}")
        return jsonify({'success': False, 'message': f'生成失败: {str(e)}'})


@app.route('/export/<int:job_id>', methods=['POST'])
def export_application(job_id):
    """导出申请材料"""
    job = db.get_job_by_id(job_id)
    application = db.get_application(job_id)
    
    if not job or not application:
        return jsonify({'success': False, 'message': '职位或申请材料不存在'})
    
    format_type = request.json.get('format', 'docx')
    
    try:
        if format_type == 'docx':
            filepath = exporter.export_to_docx(
                job, 
                application['cover_letter'], 
                application['resume_snippet'], 
                user_profile.profile
            )
        elif format_type == 'md':
            filepath = exporter.export_to_markdown(
                job, 
                application['cover_letter'], 
                application['resume_snippet'], 
                user_profile.profile
            )
        else:
            filepath = exporter.export_to_txt(
                job, 
                application['cover_letter'], 
                application['resume_snippet'], 
                user_profile.profile
            )
        
        if filepath:
            return jsonify({
                'success': True,
                'message': '导出成功',
                'filepath': filepath
            })
        else:
            return jsonify({'success': False, 'message': '导出失败'})
            
    except Exception as e:
        logger.error(f"导出失败: {e}")
        return jsonify({'success': False, 'message': f'导出失败: {str(e)}'})


@app.route('/profile', methods=['GET', 'POST'])
def manage_profile():
    """用户信息管理"""
    if request.method == 'POST':
        data = request.get_json()
        action = data.get('action')
        
        if action == 'update_personal_info':
            success = user_profile.update_personal_info(data.get('info', {}))
            return jsonify({'success': success})
        
        elif action == 'add_skill':
            success = user_profile.add_skill(
                data.get('category'), 
                data.get('skill')
            )
            return jsonify({'success': success})
        
        elif action == 'add_experience':
            success = user_profile.add_experience(data.get('experience', {}))
            return jsonify({'success': success})
        
        elif action == 'add_project':
            success = user_profile.add_project(data.get('project', {}))
            return jsonify({'success': success})
        
        elif action == 'add_education':
            success = user_profile.add_education(data.get('education', {}))
            return jsonify({'success': success})
        
        elif action == 'add_certification':
            success = user_profile.add_certification(data.get('certification', {}))
            return jsonify({'success': success})
    
    # GET 请求返回页面
    profile_data = user_profile.profile
    return render_template('profile.html', profile=profile_data)


@app.route('/api/profile')
def get_profile():
    """获取用户信息 API"""
    return jsonify(user_profile.profile)


@app.route('/api/jobs')
def api_jobs():
    """职位 API"""
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 20, type=int)
    keywords = request.args.get('keywords', '')
    location = request.args.get('location', '')
    
    offset = (page - 1) * limit
    
    if keywords or location:
        jobs = db.search_jobs(keywords, location)
    else:
        jobs = db.get_jobs(limit=limit, offset=offset)
    
    return jsonify({
        'jobs': jobs,
        'page': page,
        'limit': limit,
        'total': len(jobs)
    })


@app.route('/api/job/<int:job_id>')
def api_job_detail(job_id):
    """职位详情 API"""
    job = db.get_job_by_id(job_id)
    if not job:
        return jsonify({'error': '职位不存在'}), 404
    
    application = db.get_application(job_id)
    
    return jsonify({
        'job': job,
        'application': application
    })


@app.route('/api/stats')
def api_stats():
    """统计信息 API"""
    job_count = db.get_job_count()
    profile_summary = user_profile.get_profile_summary()
    
    return jsonify({
        'job_count': job_count,
        'profile_summary': profile_summary
    })


# WebSocket 事件处理
@socketio.on('connect')
def handle_connect():
    """客户端连接"""
    emit('status', {'message': '已连接到服务器'})


@socketio.on('scrape_jobs')
def handle_scrape_jobs(data):
    """处理职位抓取请求"""
    keywords = data.get('keywords', '')
    location = data.get('location', '')
    max_pages = data.get('max_pages', 5)
    
    emit('scrape_status', {'message': '开始抓取职位...'})
    
    try:
        count = scraper.scrape_and_save(keywords, location, '', max_pages)
        emit('scrape_complete', {
            'success': True,
            'message': f'成功抓取 {count} 个职位',
            'count': count
        })
    except Exception as e:
        emit('scrape_complete', {
            'success': False,
            'message': f'抓取失败: {str(e)}'
        })


if __name__ == '__main__':
    # 检查配置
    api_key = config.get("openai.api_key")
    if not api_key or api_key == "your-openai-api-key-here":
        print("警告: OpenAI API Key 未设置，AI 生成功能将不可用")
    
    # 启动应用
    socketio.run(app, debug=True, host='0.0.0.0', port=5000) 