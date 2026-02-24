import datetime
from functions import web_search, message

def generate_tech_briefing():
    today = datetime.date.today().strftime('%Y-%m-%d')
    output_file = f"/home/pfy/.openclaw/workspace/daily_briefing_{today}.md"

    with open(output_file, "w") as f:
        # Fetch AI news
        f.write("### AI 领域资讯\n")
        ai_news = web_search({"query": "AI news latest", "count": 5})
        for result in ai_news.get("results", []):
            f.write(f"- {result['title']} ({result['url']})\n")

        # Fetch stock market news
        f.write("\n### 股市行情情报\n")
        stock_news = web_search({"query": "Stock market news latest", "count": 5})
        for result in stock_news.get("results", []):
            f.write(f"- {result['title']} ({result['url']})\n")

    return output_file

def push_to_feishu(file_path):
    with open(file_path, "r") as f:
        content = f.read()
    message({"action": "send", "target": "频道ID", "message": content})

if __name__ == "__main__":
    briefing_file = generate_tech_briefing()
    push_to_feishu(briefing_file)