"""
Main CLI interface for AutoApply.AU
"""
import click
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from typing import List, Dict, Any
from loguru import logger

from ..scraper.seek_scraper import scraper
from ..generator.ai_generator import ai_generator
from ..profile.user_profile import user_profile
from ..utils.database import db
from ..utils.config import config


console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """AutoApply.AU - 澳洲 IT 求职自动化助手"""
    pass


@cli.command()
@click.option('--keywords', '-k', help='搜索关键词')
@click.option('--location', '-l', help='地点')
@click.option('--job-type', '-t', help='工作类型')
@click.option('--max-pages', '-m', type=int, help='最大页数')
def scrape(keywords, location, job_type, max_pages):
    """抓取职位信息"""
    if not keywords:
        keywords = Prompt.ask("请输入搜索关键词", default="python developer")
    
    if not location:
        location = Prompt.ask("请输入地点", default="Sydney")
    
    if not job_type:
        job_type = Prompt.ask("请输入工作类型", default="")
    
    if not max_pages:
        max_pages = Prompt.ask("请输入最大页数", default=5)
    
    console.print(Panel(f"开始抓取职位信息...\n关键词: {keywords}\n地点: {location}", title="职位抓取"))
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("抓取中...", total=None)
        
        try:
            count = scraper.scrape_and_save(keywords, location, job_type, max_pages)
            progress.update(task, description=f"完成！共抓取 {count} 个职位")
        except Exception as e:
            console.print(f"[red]抓取失败: {e}[/red]")
            return
    
    console.print(f"[green]成功抓取 {count} 个职位！[/green]")


@cli.command()
@click.option('--keywords', '-k', help='搜索关键词')
@click.option('--location', '-l', help='地点')
def search(keywords, location):
    """搜索已抓取的职位"""
    if not keywords:
        keywords = Prompt.ask("请输入搜索关键词")
    
    if not location:
        location = Prompt.ask("请输入地点", default="")
    
    console.print(Panel(f"搜索职位...\n关键词: {keywords}\n地点: {location}", title="职位搜索"))
    
    jobs = db.search_jobs(keywords, location)
    
    if not jobs:
        console.print("[yellow]未找到匹配的职位[/yellow]")
        return
    
    table = Table(title=f"找到 {len(jobs)} 个职位")
    table.add_column("ID", style="cyan")
    table.add_column("职位", style="green")
    table.add_column("公司", style="blue")
    table.add_column("地点", style="yellow")
    table.add_column("类型", style="magenta")
    
    for job in jobs[:20]:  # 只显示前20个
        table.add_row(
            str(job.get('id', '')),
            job.get('title', '')[:50],
            job.get('company', '')[:30],
            job.get('location', '')[:20],
            job.get('job_type', '')[:15]
        )
    
    console.print(table)
    
    if len(jobs) > 20:
        console.print(f"[yellow]还有 {len(jobs) - 20} 个职位未显示[/yellow]")


@cli.command()
@click.argument('job_id', type=int)
def generate(job_id):
    """为指定职位生成简历和求职信"""
    job = db.get_job_by_id(job_id)
    
    if not job:
        console.print(f"[red]未找到 ID 为 {job_id} 的职位[/red]")
        return
    
    console.print(Panel(f"生成申请材料...\n职位: {job.get('title')}\n公司: {job.get('company')}", title="生成申请"))
    
    # 检查用户信息
    profile_summary = user_profile.get_profile_summary()
    if profile_summary['name'] == "Not set":
        console.print("[red]请先设置用户信息！[/red]")
        return
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("生成中...", total=None)
        
        try:
            # 生成求职信
            progress.update(task, description="生成求职信...")
            cover_letter = ai_generator.generate_cover_letter(job, user_profile.profile)
            
            # 生成简历片段
            progress.update(task, description="生成简历片段...")
            resume_snippet = ai_generator.generate_resume_snippet(job, user_profile.profile)
            
            # 保存到数据库
            progress.update(task, description="保存中...")
            db.save_application(job_id, cover_letter, resume_snippet)
            
            progress.update(task, description="完成！")
            
        except Exception as e:
            console.print(f"[red]生成失败: {e}[/red]")
            return
    
    console.print("[green]申请材料生成成功！[/green]")
    
    # 显示生成的内容
    if Confirm.ask("是否查看生成的求职信？"):
        console.print(Panel(cover_letter, title="求职信"))
    
    if Confirm.ask("是否查看生成的简历片段？"):
        console.print(Panel(resume_snippet, title="简历片段"))


@cli.command()
@click.argument('job_id', type=int)
def view(job_id):
    """查看职位详情"""
    job = db.get_job_by_id(job_id)
    
    if not job:
        console.print(f"[red]未找到 ID 为 {job_id} 的职位[/red]")
        return
    
    console.print(Panel(f"职位详情", title="职位信息"))
    
    info_table = Table(show_header=False)
    info_table.add_column("字段", style="cyan")
    info_table.add_column("内容", style="white")
    
    info_table.add_row("职位", job.get('title', ''))
    info_table.add_row("公司", job.get('company', ''))
    info_table.add_row("地点", job.get('location', ''))
    info_table.add_row("薪资", job.get('salary', ''))
    info_table.add_row("类型", job.get('job_type', ''))
    info_table.add_row("发布日期", job.get('posted_date', ''))
    info_table.add_row("链接", job.get('url', ''))
    
    console.print(info_table)
    
    if job.get('description'):
        console.print(Panel(job['description'][:500] + "...", title="职位描述"))
    
    if job.get('requirements'):
        console.print(Panel(job['requirements'][:300] + "...", title="职位要求"))


@cli.command()
def profile():
    """管理用户信息"""
    console.print(Panel("用户信息管理", title="个人信息"))
    
    while True:
        choice = Prompt.ask(
            "选择操作",
            choices=["1", "2", "3", "4", "5", "6", "7", "0"],
            default="0"
        )
        
        if choice == "0":
            break
        elif choice == "1":
            _manage_personal_info()
        elif choice == "2":
            _manage_skills()
        elif choice == "3":
            _manage_experience()
        elif choice == "4":
            _manage_projects()
        elif choice == "5":
            _manage_education()
        elif choice == "6":
            _manage_certifications()
        elif choice == "7":
            _show_profile_summary()


def _manage_personal_info():
    """管理个人信息"""
    console.print(Panel("个人信息管理", title="个人信息"))
    
    current_info = user_profile.get_personal_info()
    
    name = Prompt.ask("姓名", default=current_info.get('name', ''))
    email = Prompt.ask("邮箱", default=current_info.get('email', ''))
    phone = Prompt.ask("电话", default=current_info.get('phone', ''))
    location = Prompt.ask("地点", default=current_info.get('location', ''))
    linkedin = Prompt.ask("LinkedIn", default=current_info.get('linkedin', ''))
    
    user_profile.update_personal_info({
        'name': name,
        'email': email,
        'phone': phone,
        'location': location,
        'linkedin': linkedin
    })
    
    console.print("[green]个人信息已更新！[/green]")


def _manage_skills():
    """管理技能"""
    console.print(Panel("技能管理", title="技能"))
    
    while True:
        choice = Prompt.ask(
            "选择操作",
            choices=["1", "2", "3", "0"],
            default="0"
        )
        
        if choice == "0":
            break
        elif choice == "1":
            _add_skill()
        elif choice == "2":
            _show_skills()
        elif choice == "3":
            _remove_skill()


def _add_skill():
    """添加技能"""
    categories = ["programming_languages", "frameworks", "databases", "cloud_platforms", "tools", "soft_skills"]
    
    console.print("技能类别:")
    for i, category in enumerate(categories, 1):
        console.print(f"{i}. {category}")
    
    cat_choice = Prompt.ask("选择类别", choices=[str(i) for i in range(1, len(categories) + 1)])
    category = categories[int(cat_choice) - 1]
    
    skill = Prompt.ask("输入技能名称")
    user_profile.add_skill(category, skill)
    console.print("[green]技能已添加！[/green]")


def _show_skills():
    """显示技能"""
    skills = user_profile.get_skills()
    
    for category, skill_list in skills.items():
        if skill_list:
            console.print(f"[cyan]{category}:[/cyan] {', '.join(skill_list)}")


def _remove_skill():
    """删除技能"""
    skills = user_profile.get_skills()
    
    for category, skill_list in skills.items():
        if skill_list:
            console.print(f"[cyan]{category}:[/cyan] {', '.join(skill_list)}")
    
    category = Prompt.ask("输入技能类别")
    skill = Prompt.ask("输入技能名称")
    
    user_profile.remove_skill(category, skill)
    console.print("[green]技能已删除！[/green]")


def _manage_experience():
    """管理工作经验"""
    console.print(Panel("工作经验管理", title="工作经验"))
    
    while True:
        choice = Prompt.ask(
            "选择操作",
            choices=["1", "2", "3", "0"],
            default="0"
        )
        
        if choice == "0":
            break
        elif choice == "1":
            _add_experience()
        elif choice == "2":
            _show_experience()
        elif choice == "3":
            _remove_experience()


def _add_experience():
    """添加工作经验"""
    title = Prompt.ask("职位名称")
    company = Prompt.ask("公司名称")
    duration = Prompt.ask("工作期间")
    description = Prompt.ask("工作描述")
    
    experience = {
        'title': title,
        'company': company,
        'duration': duration,
        'description': description,
        'achievements': [],
        'technologies': []
    }
    
    user_profile.add_experience(experience)
    console.print("[green]工作经验已添加！[/green]")


def _show_experience():
    """显示工作经验"""
    experience = user_profile.get_experience()
    
    for i, exp in enumerate(experience):
        console.print(f"[cyan]{i+1}. {exp.get('title')} at {exp.get('company')}[/cyan]")
        console.print(f"   期间: {exp.get('duration')}")
        console.print(f"   描述: {exp.get('description')}")


def _remove_experience():
    """删除工作经验"""
    experience = user_profile.get_experience()
    
    for i, exp in enumerate(experience):
        console.print(f"{i+1}. {exp.get('title')} at {exp.get('company')}")
    
    index = Prompt.ask("选择要删除的经验", choices=[str(i+1) for i in range(len(experience))])
    user_profile.remove_experience(int(index) - 1)
    console.print("[green]工作经验已删除！[/green]")


def _manage_projects():
    """管理项目"""
    console.print(Panel("项目管理", title="项目"))
    
    while True:
        choice = Prompt.ask(
            "选择操作",
            choices=["1", "2", "3", "0"],
            default="0"
        )
        
        if choice == "0":
            break
        elif choice == "1":
            _add_project()
        elif choice == "2":
            _show_projects()
        elif choice == "3":
            _remove_project()


def _add_project():
    """添加项目"""
    name = Prompt.ask("项目名称")
    description = Prompt.ask("项目描述")
    technologies = Prompt.ask("使用的技术")
    github = Prompt.ask("GitHub链接", default="")
    
    project = {
        'name': name,
        'description': description,
        'technologies': technologies.split(','),
        'github': github,
        'key_features': []
    }
    
    user_profile.add_project(project)
    console.print("[green]项目已添加！[/green]")


def _show_projects():
    """显示项目"""
    projects = user_profile.get_projects()
    
    for i, project in enumerate(projects):
        console.print(f"[cyan]{i+1}. {project.get('name')}[/cyan]")
        console.print(f"   描述: {project.get('description')}")
        console.print(f"   技术: {', '.join(project.get('technologies', []))}")


def _remove_project():
    """删除项目"""
    projects = user_profile.get_projects()
    
    for i, project in enumerate(projects):
        console.print(f"{i+1}. {project.get('name')}")
    
    index = Prompt.ask("选择要删除的项目", choices=[str(i+1) for i in range(len(projects))])
    user_profile.remove_project(int(index) - 1)
    console.print("[green]项目已删除！[/green]")


def _manage_education():
    """管理教育背景"""
    console.print(Panel("教育背景管理", title="教育"))
    
    degree = Prompt.ask("学位")
    institution = Prompt.ask("学校")
    year = Prompt.ask("毕业年份")
    gpa = Prompt.ask("GPA", default="")
    
    education = {
        'degree': degree,
        'institution': institution,
        'year': year,
        'gpa': gpa,
        'relevant_courses': []
    }
    
    user_profile.add_education(education)
    console.print("[green]教育背景已添加！[/green]")


def _manage_certifications():
    """管理证书"""
    console.print(Panel("证书管理", title="证书"))
    
    name = Prompt.ask("证书名称")
    issuer = Prompt.ask("颁发机构")
    year = Prompt.ask("获得年份")
    
    certification = {
        'name': name,
        'issuer': issuer,
        'year': year
    }
    
    user_profile.add_certification(certification)
    console.print("[green]证书已添加！[/green]")


def _show_profile_summary():
    """显示个人信息摘要"""
    summary = user_profile.get_profile_summary()
    
    console.print(Panel("个人信息摘要", title="摘要"))
    
    info_table = Table(show_header=False)
    info_table.add_column("字段", style="cyan")
    info_table.add_column("内容", style="white")
    
    info_table.add_row("姓名", summary['name'])
    info_table.add_row("邮箱", summary['email'])
    info_table.add_row("地点", summary['location'])
    info_table.add_row("技能数量", str(summary['total_skills']))
    info_table.add_row("工作经验", str(summary['experience_count']))
    info_table.add_row("项目数量", str(summary['project_count']))
    info_table.add_row("教育背景", str(summary['education_count']))
    info_table.add_row("证书数量", str(summary['certification_count']))
    
    console.print(info_table)


@cli.command()
def list_jobs():
    """列出所有职位"""
    jobs = db.get_jobs(limit=50)
    
    if not jobs:
        console.print("[yellow]数据库中没有职位[/yellow]")
        return
    
    table = Table(title=f"数据库中的职位 ({len(jobs)} 个)")
    table.add_column("ID", style="cyan")
    table.add_column("职位", style="green")
    table.add_column("公司", style="blue")
    table.add_column("地点", style="yellow")
    table.add_column("类型", style="magenta")
    
    for job in jobs:
        table.add_row(
            str(job.get('id', '')),
            job.get('title', '')[:50],
            job.get('company', '')[:30],
            job.get('location', '')[:20],
            job.get('job_type', '')[:15]
        )
    
    console.print(table)


@cli.command()
def status():
    """显示系统状态"""
    job_count = db.get_job_count()
    profile_summary = user_profile.get_profile_summary()
    
    console.print(Panel("系统状态", title="状态"))
    
    status_table = Table(show_header=False)
    status_table.add_column("项目", style="cyan")
    status_table.add_column("状态", style="white")
    
    status_table.add_row("数据库中的职位", str(job_count))
    status_table.add_row("用户姓名", profile_summary['name'])
    status_table.add_row("用户邮箱", profile_summary['email'])
    status_table.add_row("技能数量", str(profile_summary['total_skills']))
    status_table.add_row("工作经验", str(profile_summary['experience_count']))
    status_table.add_row("项目数量", str(profile_summary['project_count']))
    
    console.print(status_table)


if __name__ == '__main__':
    cli() 