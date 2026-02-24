#!/bin/bash

# 定义生成简报的脚本
# 定时任务：每天早上 9:00 执行
# 内容来源：网络抓取 AI 和股市相关情报
# 简报条数：10 条

output_file="/home/pfy/.openclaw/workspace/daily_briefing_`date +'%Y-%m-%d'`.md"

# 抓取AI领域资讯
echo "### AI 领域资讯" > "$output_file"
web_search --query "AI news latest" --count 5 >> "$output_file"

# 抓取股市资讯
echo "### 股市行情情报" >> "$output_file"
web_search --query "Stock market news latest" --count 5 >> "$output_file"

# 推送结果
feishu_message --target "频道ID" --message "$output_file"

exit 0