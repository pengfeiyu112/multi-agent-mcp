# OpenClaw 联网搜索策略（固化版）

目标：
- **默认不使用 Brave / Perplexity API**（即使可用也禁用）。
- **优先无账号/无 Cookie/无 Docker** 的链路（保守策略）。
- 需要时逐级升级能力，保证“能搜到 + 能解析 + 可追溯”。

---

## 总原则（Hard Rules）

1) **禁止**：`web_search`（Brave API）与任何 Perplexity API 相关能力。
2) **优先结构化来源**：能直接拿到官方 JSON / RSS / sitemap，就不要搜网页。
3) **先拿链接，后做解析**：搜索阶段产出候选 URL；解析阶段用 `web_fetch` / `content-extract` / `mineru-extract`。
4) **可追溯输出**：所有结论尽量附来源链接；必要时附抓取时间。

---

## 分层决策树（默认执行顺序）

### L0. 直连官方入口（最快/最准/最省 token）
适用：热榜、榜单、公开接口、RSS。
- 例：今日头条热榜
  - `https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc`（JSON）
- 例：GitHub Trending（已有 `github-trending-cn` skill）

如果 L0 失败 → L1。

### L1. Tavily（主力通用搜索）
适用：大多数“查资料/查背景/找页面”的任务。
- 优点：专门为 Agent 优化，返回更干净。
- 技能：`skills/tavily-search`。

如果 Tavily 结果不足（中文长尾、站内、或需要多视角）→ L2。

### L2. Multi Search Engine（无 API 多引擎兜底）
适用：
- 中文站内 / 热门门户（头条、微信搜狗、360、搜狗等）
- 需要多引擎交叉验证
- 不想用任何付费 API

用法：按 skill 中的 URL 模板拼接，然后 `web_fetch(url)` 抓结果页/JSON。
- 技能：`skills/multi-search-engine`

如果结果页抓取被反爬/内容很乱 → L3。

### L3. 解析增强（网页 → 干净 Markdown）
适用：公众号、复杂排版、表格、长文、PDF。
优先级：
1. `web_fetch`（够用就不升级）
2. `content-extract`（你这里最常用，尤其微信文章）
3. `mineru-extract`（高保真，适合表格/公式/OCR）

如果仍不行（必须点按钮/滚动/加载更多）→ L4。

### L4. Browser 自动化（交互式抓取）
适用：
- 需要点击确认/滚动/分页/加载更多
- 站点对非浏览器抓取限制严格

工具：`browser`（Playwright 控制）。
原则：只在必要时用；优先抓关键内容/链接，不做长时间“刷页面”。

如果目标是特定平台内容（X/小红书/B站/Reddit 等）并且需要账号态 → L5。

### L5. 平台聚合（高风险：Cookie/Docker/账号）
适用：平台内容抓取、订阅流。
- `agent-reach`（已安装在 `~/.openclaw/skills/agent-reach`）

保守策略：
- 默认不用；只有用户明确要求“抓某平台内容”且 L0-L4 不满足时启用。
- 使用小号；不在提示词里泄露 Cookie；必要时隔离运行。

---

## 任务类型 → 推荐链路

- **查定义/查背景/找资料**：L1 → L2 → L3
- **中文门户/站内搜索**：L2（Baidu/360/Sogou/Toutiao/WeChat Sogou）→ L3
- **榜单/热榜/趋势**：L0（官方 JSON/RSS）→ L2（补充）
- **公众号文章**：L3（content-extract 优先）
- **需要交互**：L4
- **平台内容抓取**：L5（需用户确认）

---

## 兜底策略（最终一定给结果）

如果所有链路都失败：
1) 明确说明失败点（访问受限/反爬/需要登录/网络不可达）。
2) 给出可替代来源（同主题的可访问网站/镜像/RSS）。
3) 如需账号或 Cookie：向用户发起一次明确的授权确认。

---

## 当前环境已知约束

- `web_search`（Brave）未配置 API key，且策略上禁用。
- WSL2 场景下，涉及 Cookie/浏览器态的抓取要更谨慎（优先无账号方案）。
