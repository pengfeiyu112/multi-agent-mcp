#!/usr/bin/env python3
"""
Research MCP Server - 研究工具MCP服务器
提供文献搜索、数据分析等研究相关的工具
"""

import asyncio
import json
import requests
from typing import Any, Dict, List
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import (
    Resource, 
    Tool, 
    TextContent, 
    ImageContent, 
    EmbeddedResource
)
import mcp.types as types

# 创建服务器实例
server = Server("research-server")

@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """
    列出所有可用的工具
    """
    return [
        Tool(
            name="search_arxiv",
            description="Search for academic papers on arXiv",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query for papers"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 5
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="calculate",
            description="Perform basic mathematical calculations",
            inputSchema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Mathematical expression to evaluate (e.g., '2+2', '10*5', 'sqrt(16)')"
                    }
                },
                "required": ["expression"]
            }
        ),
        Tool(
            name="web_search",
            description="Search the web for information",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    },
                    "num_results": {
                        "type": "integer",
                        "description": "Number of results to return",
                        "default": 3
                    }
                },
                "required": ["query"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """
    处理工具调用请求
    """
    if name == "search_arxiv":
        return await search_arxiv_papers(arguments)
    elif name == "calculate":
        return await calculate_expression(arguments)
    elif name == "web_search":
        return await web_search(arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")

async def search_arxiv_papers(arguments: dict) -> list[types.TextContent]:
    """
    搜索arXiv论文
    """
    query = arguments.get("query", "")
    max_results = arguments.get("max_results", 5)
    
    try:
        # arXiv API URL
        url = f"http://export.arxiv.org/api/query"
        params = {
            'search_query': f'all:{query}',
            'start': 0,
            'max_results': max_results,
            'sortBy': 'relevance',
            'sortOrder': 'descending'
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        # 解析XML响应 (简化版本)
        content = response.text
        
        # 简单的文本解析 (实际应用中应该使用XML解析器)
        papers = []
        entries = content.split('<entry>')
        
        for i, entry in enumerate(entries[1:max_results+1]):  # 跳过第一个空条目
            try:
                # 提取标题
                title_start = entry.find('<title>') + 7
                title_end = entry.find('</title>')
                title = entry[title_start:title_end].strip() if title_start > 6 else "No title"
                
                # 提取作者
                author_start = entry.find('<name>') + 6
                author_end = entry.find('</name>')
                author = entry[author_start:author_end].strip() if author_start > 5 else "Unknown author"
                
                # 提取摘要
                summary_start = entry.find('<summary>') + 9
                summary_end = entry.find('</summary>')
                summary = entry[summary_start:summary_end].strip() if summary_start > 8 else "No summary"
                
                # 提取链接
                link_start = entry.find('http://arxiv.org/abs/')
                link_end = entry.find('"', link_start) if link_start != -1 else -1
                link = entry[link_start:link_end] if link_start != -1 and link_end != -1 else "No link"
                
                papers.append({
                    "title": title,
                    "author": author,
                    "summary": summary[:200] + "..." if len(summary) > 200 else summary,
                    "link": link
                })
            except Exception as e:
                continue
        
        if not papers:
            result = f"No papers found for query: {query}"
        else:
            result = f"Found {len(papers)} papers for '{query}':\n\n"
            for i, paper in enumerate(papers, 1):
                result += f"{i}. **{paper['title']}**\n"
                result += f"   Author: {paper['author']}\n"
                result += f"   Summary: {paper['summary']}\n"
                result += f"   Link: {paper['link']}\n\n"
        
        return [types.TextContent(type="text", text=result)]
        
    except Exception as e:
        error_msg = f"Error searching arXiv: {str(e)}"
        return [types.TextContent(type="text", text=error_msg)]

async def calculate_expression(arguments: dict) -> list[types.TextContent]:
    """
    计算数学表达式
    """
    expression = arguments.get("expression", "")
    
    try:
        # 安全的数学计算
        import math
        
        # 允许的函数和常量
        allowed_names = {
            k: v for k, v in math.__dict__.items() if not k.startswith("__")
        }
        allowed_names.update({"abs": abs, "round": round, "min": min, "max": max})
        
        # 计算表达式
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        
        return [types.TextContent(
            type="text", 
            text=f"计算结果: {expression} = {result}"
        )]
        
    except Exception as e:
        error_msg = f"计算错误: {str(e)}"
        return [types.TextContent(type="text", text=error_msg)]

async def web_search(arguments: dict) -> list[types.TextContent]:
    """
    网络搜索 (模拟实现)
    """
    query = arguments.get("query", "")
    num_results = arguments.get("num_results", 3)
    
    # 这里是一个模拟的搜索结果
    # 实际应用中，你可以集成真实的搜索API，如Google Custom Search API
    mock_results = [
        {
            "title": f"搜索结果 1: {query}",
            "url": "https://example1.com",
            "snippet": f"这是关于 '{query}' 的第一个搜索结果的摘要..."
        },
        {
            "title": f"搜索结果 2: {query}",
            "url": "https://example2.com", 
            "snippet": f"这是关于 '{query}' 的第二个搜索结果的摘要..."
        },
        {
            "title": f"搜索结果 3: {query}",
            "url": "https://example3.com",
            "snippet": f"这是关于 '{query}' 的第三个搜索结果的摘要..."
        }
    ]
    
    results_text = f"网络搜索结果 (查询: '{query}'):\n\n"
    
    for i, result in enumerate(mock_results[:num_results], 1):
        results_text += f"{i}. **{result['title']}**\n"
        results_text += f"   URL: {result['url']}\n"
        results_text += f"   摘要: {result['snippet']}\n\n"
    
    return [types.TextContent(type="text", text=results_text)]

async def main():
    # 运行服务器
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="research-server",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())