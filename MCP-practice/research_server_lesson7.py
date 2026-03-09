#!/usr/bin/env python3
"""
第7课：带有资源和提示功能的研究服务器
演示如何在MCP服务器中实现Resources和Prompts功能
"""

import json
import os
import asyncio
from typing import Dict, Any, List
import httpx
from fastmcp import FastMCP

# 初始化FastMCP服务器
mcp = FastMCP("Research Server with Resources and Prompts")

# 配置
PAPER_DIR = "papers"
ARXIV_API_URL = "http://export.arxiv.org/api/query"

def ensure_papers_directory():
    """确保papers目录存在"""
    if not os.path.exists(PAPER_DIR):
        os.makedirs(PAPER_DIR)

# ==================== 工具函数 ====================

@mcp.tool()
def search_papers(topic: str, max_results: int = 5) -> str:
    """
    搜索arXiv上的学术论文
    
    Args:
        topic: 搜索主题
        max_results: 最大结果数量
    """
    try:
        # 构建搜索查询
        query = f"all:{topic}"
        params = {
            'search_query': query,
            'start': 0,
            'max_results': max_results,
            'sortBy': 'relevance',
            'sortOrder': 'descending'
        }
        
        # 发送请求到arXiv API
        response = httpx.get(ARXIV_API_URL, params=params, timeout=30.0)
        response.raise_for_status()
        
        # 解析XML响应
        import xml.etree.ElementTree as ET
        root = ET.fromstring(response.content)
        
        # 提取论文信息
        papers = []
        entries = root.findall('.//{http://www.w3.org/2005/Atom}entry')
        
        for entry in entries:
            title = entry.find('.//{http://www.w3.org/2005/Atom}title').text.strip()
            summary = entry.find('.//{http://www.w3.org/2005/Atom}summary').text.strip()
            
            # 提取作者
            authors = []
            for author in entry.findall('.//{http://www.w3.org/2005/Atom}author'):
                name = author.find('.//{http://www.w3.org/2005/Atom}name').text
                authors.append(name)
            
            # 提取发布日期
            published = entry.find('.//{http://www.w3.org/2005/Atom}published').text
            
            # 提取PDF链接
            pdf_url = ""
            for link in entry.findall('.//{http://www.w3.org/2005/Atom}link'):
                if link.get('type') == 'application/pdf':
                    pdf_url = link.get('href')
                    break
            
            # 提取arXiv ID
            arxiv_id = entry.find('.//{http://www.w3.org/2005/Atom}id').text.split('/')[-1]
            
            papers.append({
                'id': arxiv_id,
                'title': title,
                'authors': authors,
                'summary': summary,
                'published': published,
                'pdf_url': pdf_url
            })
        
        # 保存论文信息
        save_papers_info(topic, papers)
        
        # 格式化返回结果
        result = f"找到 {len(papers)} 篇关于 '{topic}' 的论文:\n\n"
        for i, paper in enumerate(papers, 1):
            result += f"{i}. **{paper['title']}**\n"
            result += f"   作者: {', '.join(paper['authors'])}\n"
            result += f"   发布: {paper['published'][:10]}\n"
            result += f"   摘要: {paper['summary'][:200]}...\n\n"
        
        return result
        
    except Exception as e:
        return f"搜索论文时出错: {str(e)}"

def save_papers_info(topic: str, papers: List[Dict[str, Any]]):
    """保存论文信息到JSON文件"""
    ensure_papers_directory()
    
    # 创建主题目录
    topic_dir = topic.lower().replace(" ", "_")
    topic_path = os.path.join(PAPER_DIR, topic_dir)
    if not os.path.exists(topic_path):
        os.makedirs(topic_path)
    
    # 保存论文信息
    papers_file = os.path.join(topic_path, "papers_info.json")
    papers_dict = {paper['id']: paper for paper in papers}
    
    with open(papers_file, 'w', encoding='utf-8') as f:
        json.dump(papers_dict, f, indent=2, ensure_ascii=False)

# ==================== 资源定义 ====================

@mcp.resource("papers://folders")
def get_available_folders() -> str:
    """
    列出papers目录中所有可用的主题文件夹
    
    此资源提供所有可用主题文件夹的简单列表
    """
    folders = []
    
    # 获取所有主题目录
    if os.path.exists(PAPER_DIR):
        for topic_dir in os.listdir(PAPER_DIR):
            topic_path = os.path.join(PAPER_DIR, topic_dir)
            if os.path.isdir(topic_path):
                papers_file = os.path.join(topic_path, "papers_info.json")
                if os.path.exists(papers_file):
                    folders.append(topic_dir)
    
    # 创建markdown格式的内容
    content = "# 可用研究主题\n\n"
    if folders:
        content += "以下是已研究的主题列表：\n\n"
        for folder in folders:
            # 将下划线替换为空格并首字母大写
            display_name = folder.replace('_', ' ').title()
            content += f"- **{display_name}** (使用 @{folder} 访问)\n"
        content += f"\n💡 **使用方法**: 输入 @主题名 来查看该主题的详细论文信息\n"
        content += f"📝 **示例**: @ai_interpretability 或 @llm_reasoning\n"
    else:
        content += "暂无已研究的主题。\n\n"
        content += "💡 **提示**: 使用 search_papers 工具搜索新主题的论文！\n"
    
    return content

@mcp.resource("papers://{topic}")
def get_topic_papers(topic: str) -> str:
    """
    获取特定主题的详细论文信息
    
    Args:
        topic: 要检索论文的研究主题
    """
    topic_dir = topic.lower().replace(" ", "_")
    papers_file = os.path.join(PAPER_DIR, topic_dir, "papers_info.json")
    
    if not os.path.exists(papers_file):
        return f"# 未找到主题: {topic}\n\n❌ 该主题暂无论文数据。\n\n💡 **建议**: 先使用 search_papers 工具搜索该主题的论文。"
    
    try:
        with open(papers_file, 'r', encoding='utf-8') as f:
            papers_data = json.load(f)
        
        # 创建详细的markdown内容
        display_topic = topic.replace('_', ' ').title()
        content = f"# 📚 {display_topic} 研究论文集\n\n"
        content += f"📊 **论文总数**: {len(papers_data)}\n"
        content += f"🔍 **主题**: {display_topic}\n\n"
        content += "---\n\n"
        
        for i, (paper_id, paper_info) in enumerate(papers_data.items(), 1):
            content += f"## {i}. {paper_info['title']}\n\n"
            content += f"**📄 论文ID**: `{paper_id}`\n\n"
            content += f"**👥 作者**: {', '.join(paper_info['authors'])}\n\n"
            content += f"**📅 发布日期**: {paper_info['published'][:10]}\n\n"
            content += f"**🔗 PDF链接**: [{paper_info['pdf_url']}]({paper_info['pdf_url']})\n\n"
            
            # 摘要处理
            summary = paper_info['summary']
            if len(summary) > 500:
                summary = summary[:500] + "..."
            content += f"**📝 摘要**:\n{summary}\n\n"
            content += "---\n\n"
        
        content += f"💡 **提示**: 可以使用这些论文ID进行进一步的研究和引用。\n"
        
        return content
        
    except json.JSONDecodeError:
        return f"# ❌ 数据读取错误\n\n主题 '{topic}' 的论文数据文件已损坏。"
    except Exception as e:
        return f"# ❌ 系统错误\n\n读取主题 '{topic}' 时发生错误: {str(e)}"

# ==================== 提示模板定义 ====================

@mcp.prompt()
def generate_search_prompt(topic: str, num_papers: int = 5) -> str:
    """为Claude生成搜索和讨论特定主题学术论文的提示模板"""
    return f"""🔍 **学术论文研究任务**

请使用 search_papers 工具搜索关于 '{topic}' 的 {num_papers} 篇学术论文，并按照以下详细步骤进行分析：

## 📋 执行步骤

### 1️⃣ 论文搜索
- 使用: `search_papers(topic='{topic}', max_results={num_papers})`
- 确保搜索结果的相关性和质量

### 2️⃣ 信息提取
对每篇论文提取以下关键信息：
- 📄 **论文标题**
- 👥 **作者列表**
- 📅 **发表日期**
- 🎯 **主要发现摘要**
- 💡 **核心贡献或创新点**
- 🔬 **研究方法论**
- 🔗 **与主题 '{topic}' 的相关性分析**

### 3️⃣ 综合分析
提供包含以下内容的深度分析：
- 🌐 **'{topic}' 领域研究现状概述**
- 📈 **论文间的共同主题和发展趋势**
- 🔍 **识别的研究空白和未来方向**
- ⭐ **该领域最具影响力的研究成果**
- 🤝 **不同研究方法的比较分析**

### 4️⃣ 结果呈现
请使用以下结构化格式组织发现：

```
# {topic.title()} 领域研究报告

## 📊 研究概览
[整体研究状况描述]

## 📚 论文详细分析
### 论文1: [标题]
- **作者**: [作者列表]
- **日期**: [发表日期]
- **核心贡献**: [主要贡献]
- **方法**: [研究方法]
- **相关性**: [与主题的关联度]

[重复其他论文...]

## 🔍 深度洞察
### 研究趋势
[分析发展趋势]

### 方法论比较
[不同方法的对比]

### 研究空白
[未来研究方向]

## 💡 结论与建议
[总结性观点和建议]
```

## 🎯 质量要求
- ✅ 确保信息准确性和完整性
- ✅ 提供深入的分析而非简单罗列
- ✅ 突出论文间的联系和差异
- ✅ 给出具有洞察力的结论

开始执行任务，为 '{topic}' 领域提供全面的学术研究分析！"""

@mcp.prompt()
def generate_comparison_prompt(topic1: str, topic2: str, num_papers: int = 3) -> str:
    """生成比较两个研究主题的提示模板"""
    return f"""🔄 **双主题对比研究任务**

请分别搜索关于 '{topic1}' 和 '{topic2}' 的学术论文，并进行深度对比分析。

## 📋 执行计划

### 阶段1: 数据收集
1. 搜索 '{topic1}' 相关论文: `search_papers(topic='{topic1}', max_results={num_papers})`
2. 搜索 '{topic2}' 相关论文: `search_papers(topic='{topic2}', max_results={num_papers})`

### 阶段2: 对比分析框架

#### 🎯 研究焦点对比
- **{topic1}** 的核心关注点
- **{topic2}** 的核心关注点
- 两个领域的交集与差异

#### 🔬 方法论对比
- 各领域主流研究方法
- 技术路线的异同
- 评估标准的差异

#### 📈 发展趋势对比
- 各领域的发展阶段
- 研究热点的演变
- 未来发展方向预测

#### 💡 创新点对比
- 各领域的突破性进展
- 解决问题的不同思路
- 技术转移的可能性

### 阶段3: 结果呈现

```
# {topic1.title()} vs {topic2.title()} 对比研究报告

## 🔍 研究概览
### {topic1.title()}
[领域概述]

### {topic2.title()}
[领域概述]

## 📊 详细对比分析
| 对比维度 | {topic1.title()} | {topic2.title()} |
|---------|------------------|------------------|
| 研究焦点 | [内容] | [内容] |
| 主要方法 | [内容] | [内容] |
| 发展阶段 | [内容] | [内容] |
| 应用领域 | [内容] | [内容] |

## 🤝 交叉融合机会
[分析两个领域的结合点]

## 🚀 未来发展建议
[基于对比分析的建议]
```

开始执行这个对比研究任务！"""

if __name__ == "__main__":
    # 确保目录存在
    ensure_papers_directory()
    
    # 运行服务器
    mcp.run()
