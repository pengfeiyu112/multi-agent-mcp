#!/usr/bin/env python3
"""
测试修复后的多文档正则表达式
"""

import re
from typing import List, Tuple

def _extract_multiple_document_references(user_input: str) -> Tuple[List[str], str]:
    """提取多个文档引用和问题"""
    
    # 更精确的文档名匹配模式
    # 匹配 @文档名.扩展名 格式，文档名可以包含字母、数字、下划线、中文
    doc_pattern = r'@([a-zA-Z0-9_\-\u4e00-\u9fff]+\.[a-zA-Z0-9]+)'
    documents = re.findall(doc_pattern, user_input)
    
    if not documents:
        return [], user_input
    
    # 移除所有文档引用，剩下的就是问题
    question = user_input
    for doc in documents:
        # 移除 @文档名 及其后面可能的空格
        question = re.sub(f'@{re.escape(doc)}\\s*', '', question)
    
    question = question.strip()
    
    # 如果没有问题，提供默认问题
    if not question:
        if len(documents) == 1:
            question = "请解析这个文档"
        else:
            question = "请分析这些文档的关系"
    
    return documents, question

# 测试用例
test_cases = [
    "@FreRec.jpg @test.docx 这两个文件有什么关系",
    "@sample_text.txt这个文档讲了什么",
    "@专利.docx @test1.docx 对比分析",
    "@sample.pdf",
    "@doc1.docx @doc2.xlsx @doc3.pptx 三个文档的共同点",
]

print("🧪 测试修复后的多文档正则表达式...")
for test_input in test_cases:
    docs, question = _extract_multiple_document_references(test_input)
    print(f"\n输入: {test_input}")
    print(f"  文档列表: {docs}")
    print(f"  问题: '{question}'")
    print(f"  文档数量: {len(docs)}")
