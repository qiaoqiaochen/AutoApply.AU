# AutoApply.AU — 澳洲 IT 求职自动化助手

## 项目简介

AutoApply.AU 是一个自动化工具，帮助用户从澳洲招聘平台（如 Seek）抓取 IT 类岗位信息，并基于职位描述自动生成个性化的简历（Resume）和求职信（Cover Letter）。

## 核心功能

### 1. 职位抓取器（Job Scraper）
- 从 Seek.com.au 抓取澳洲 IT 类职位信息
- 支持分页抓取，防止被封禁
- 抓取字段：职位名称、公司、链接、职位描述
- 数据存储：SQLite 数据库

### 2. 简历/求职信生成器（Resume + Cover Letter Generator）
- 基于 OpenAI ChatGPT API
- 输入：职位描述 + 用户技能与项目关键词
- 输出：个性化 Cover Letter（300~400字）+ Resume Snippet
- 支持自定义 prompt 模板

### 3. 用户技能信息管理模块（User Profile）
- 用户技能关键词、教育背景、项目描述管理
- 本地 JSON 文件存储
- AI 生成器自动引用匹配 JD

### 4. 命令行界面 CLI
- 搜索并选择已抓取的职位
- 自动触发简历/求职信生成
- 输出为 .docx 或 .pdf 文件

## 项目结构

```
AutoApply.AU/
├── src/
│   ├── scraper/           # 职位抓取模块
│   ├── generator/         # 简历生成模块
│   ├── profile/          # 用户信息管理
│   ├── cli/              # 命令行界面
│   └── utils/            # 工具函数
├── data/                 # 数据存储
├── templates/            # 模板文件
├── config/              # 配置文件
├── requirements.txt     # 依赖包
└── main.py             # 主程序入口
```

## 安装与使用

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置环境变量
```bash
cp config/config.example.json config/config.json
# 编辑 config.json，添加 OpenAI API Key
```

### 3. 设置用户信息
```bash
cp config/user_profile.example.json config/user_profile.json
# 编辑 user_profile.json，添加个人信息
```

### 4. 运行程序
```bash
python main.py
```

## 技术栈

- **Python 3.8+**
- **Flask/FastAPI** - Web 框架
- **SQLite** - 本地数据库
- **OpenAI API** - AI 生成
- **BeautifulSoup/Scrapy** - 网页抓取
- **python-docx** - Word 文档生成
- **pdfkit** - PDF 生成

## 注意事项

- 请遵守网站的爬虫协议
- 合理设置抓取间隔，避免被封禁
- 妥善保管 OpenAI API Key
- 定期备份用户数据

## 许可证

MIT License 