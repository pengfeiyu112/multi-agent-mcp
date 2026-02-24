# 触发条件
当用户发送 Bilibili 或 YouTube 链接，或明确要求“下载这个视频”时。

# 执行步骤
1. 解析用户提供的 URL。
2. 使用系统自带的 terminal 工具，执行命令：`yt-dlp "视频链接" -o "~/Downloads/%(title)s.%(ext)s"`
3. 等待命令执行完成。

# 输出格式
告诉用户视频已成功下载，并提供保存的文件路径（如：~/Downloads/xxx.mp4）。
