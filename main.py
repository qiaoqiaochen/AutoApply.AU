#!/usr/bin/env python3
"""
AutoApply.AU - 澳洲 IT 求职自动化助手
主程序入口
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from src.cli.main_cli import cli
from src.utils.config import config
from src.profile.user_profile import user_profile


def setup_logging():
    """设置日志"""
    log_file = config.get("logging.file", "logs/app.log")
    log_level = config.get("logging.level", "INFO")
    
    # 创建日志目录
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 配置日志
    logger.remove()  # 移除默认处理器
    logger.add(
        log_file,
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        rotation="10 MB",
        retention="7 days"
    )
    logger.add(
        sys.stderr,
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )


def check_setup():
    """检查系统设置"""
    console = Console()
    
    # 检查配置文件
    if not Path("config/config.json").exists():
        console.print(Panel(
            "请先复制配置文件：\n"
            "cp config/config.example.json config/config.json\n"
            "然后编辑 config.json 添加 OpenAI API Key",
            title="配置缺失",
            border_style="red"
        ))
        return False
    
    # 检查用户信息
    profile_summary = user_profile.get_profile_summary()
    if profile_summary['name'] == "Not set":
        console.print(Panel(
            "请先设置用户信息：\n"
            "python main.py profile",
            title="用户信息未设置",
            border_style="yellow"
        ))
    
    # 检查 OpenAI API Key
    api_key = config.get("openai.api_key")
    if not api_key or api_key == "your-openai-api-key-here":
        console.print(Panel(
            "请在 config/config.json 中设置 OpenAI API Key",
            title="API Key 未设置",
            border_style="red"
        ))
        return False
    
    return True


def main():
    """主函数"""
    console = Console()
    
    # 显示欢迎信息
    welcome_text = Text()
    welcome_text.append("AutoApply.AU", style="bold blue")
    welcome_text.append("\n澳洲 IT 求职自动化助手", style="green")
    welcome_text.append("\n\n帮助您自动抓取职位信息并生成个性化申请材料", style="white")
    
    console.print(Panel(welcome_text, title="欢迎", border_style="blue"))
    
    # 设置日志
    setup_logging()
    
    # 检查设置
    if not check_setup():
        sys.exit(1)
    
    # 运行 CLI
    try:
        cli()
    except KeyboardInterrupt:
        console.print("\n[yellow]程序已退出[/yellow]")
    except Exception as e:
        logger.error(f"程序运行错误: {e}")
        console.print(f"[red]程序运行错误: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main() 