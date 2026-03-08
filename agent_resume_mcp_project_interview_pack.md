# MCP + LangGraph Agent 系统项目｜面试背诵语料（可直接照读）

> 面向：Agent 开发 / Agent Platform / Tooling / LLM 应用工程岗
>
> 项目主线定位：**Agent 系统（编排 + 质量闭环）**，以 **MCP 工具协议化**为差异化锚点。

---

## 0. 一句话标签（写在简历项目名后面也行）
- **“MCP 工具服务 + LangGraph 编排 + 多角色质量闭环的文档智能 Agent 系统”**

---

## 1) 30 秒整体项目介绍（必背）

> 我做的是一个面向文档处理场景的 Agent 系统。核心不是做一个单点应用，而是把文档能力抽象成 **MCP Tools**（解析/分析/问答/格式探测等），然后用 **LangGraph** 把工具调用固化成可控的工作流：Planner 负责生成调用计划，Executor 负责调用 MCP tools 产出中间结果，Verifier 负责做引用一致性与幻觉防护，形成“质量闭环”。工程上我补齐了 HTTP `/mcp/` 标准启动、工具发现/调用、配置脱敏和 smoke test，保证项目可复现、可开源、也能被其它 agent/client 复用。

---

## 2) 60 秒 STAR 展开（可背可改）

### S（Situation）
- 真实需求：文档解析/问答这类能力经常被各个项目重复实现，但耦合在具体应用里，不便复用；同时 Agent 在工具调用链路里容易出现 **“没检索到也胡答”** 的质量问题。

### T（Task）
- 目标：把文档能力做成**协议化工具层（MCP）**，并构建一个可控、可复现的 **Agent 工作流**，支持失败回退与质量校验，能在不同环境下稳定跑通。

### A（Action）
- **工具层（MCP）**：用 FastMCP 实现 MCP Server，统一 tools schema，支持工具发现（list）与标准调用（call），HTTP transport 走 `/mcp/`。
- **编排层（LangGraph）**：把“解析→索引/检索→生成→报告”做成状态机/图（Graph），显式管理状态（选中文档、chunks、引用、答案）。
- **多智能体/质量闭环（Multi-Agent）**：
  - Planner Agent：生成结构化工具调用计划（Plan）。
  - Executor Agent：执行 MCP Tools 并产出执行轨迹（Trace）+ 候选答案。
  - Verifier Agent：审计引用一致性与空检索防幻觉，输出判定（Verdict）并触发重试。
- **可复现交付**：去除硬编码 key，提供 `.env.example`；补 smoke test 脚本，保证无 embedding key 时也能通过 TF‑IDF 回退跑完整链路。

### R（Result）
- 形成“工具协议化 + 编排可控 + 质量闭环”的 Agent 系统骨架：可以把文档能力作为通用工具服务复用，Agent 侧只管编排与策略；并且在 key/依赖不完整的环境下仍可跑通 demo。

---

## 3) 口述架构图（1 分钟，强背）

> 整体分三层：**工具服务层、编排层、模型/存储层**。
>
> 1）工具服务层是一个 MCP Server（FastMCP），暴露 `parse_document / analyze_document / ask_document ...` 等工具。它负责把文档解析、内容结构化、报告生成能力封装成标准接口。
>
> 2）编排层用 LangGraph：把用户请求转成一个图式工作流。Planner 节点先做意图识别与计划生成；Executor 节点去调用 MCP tools、产出中间结果；Verifier 节点做引用一致性和失败回退。
>
> 3）模型/存储层包括：文档缓存、分块与检索索引（embedding 可用则向量检索，否则 TF‑IDF 回退），以及 LLM Adapter（OpenAI-compatible/DashScope 可切换）。
>
> 这样 server 与 agent 解耦：MCP Server 可以被任何 agent/client 复用，而 Agent 侧可以快速替换策略与工作流。

---

## 4) 核心机制（面试官追问高频点）

### 4.1 为什么 MCP 是差异化？（你要讲“协议价值”）
- MCP 不是“又一个 tool calling”，而是把工具抽象成跨模型/跨框架可复用的**协议层**。
- 价值：
  1) 解耦：工具能力从应用中剥离为服务（server）；
  2) 可移植：不同 agent / IDE / client 都能复用；
  3) 可治理：统一 schema、权限、日志、版本；
  4) 更利于平台化/生态化。

### 4.2 为什么需要 LangGraph？（你要讲“可控性”）
- 把 agent 的思考/工具调用从黑盒 prompt，变成**显式图结构**：
  - 状态可追踪（selected_doc / retrieved_chunks / citations）
  - 分支可控（检索为空→二次检索/降级→提示补充）
  - 容错/重试清晰（每个节点可局部重跑）

### 4.3 多 Agent（多角色）怎么“切合实际”？
- 我做的是“**角色分工 + 质量闭环**”，不是堆概念：
  - Planner：负责决策与计划
  - Executor：负责调用工具与生成中间结果
  - Verifier：负责校验引用与防幻觉
- 多角色带来收益：可解释性更强、质量更稳定，也便于替换策略（例如 Verifier 可以接规则/小模型）。

### 4.4 为什么要 TF‑IDF 回退？（工程现实）
- 很多环境只有 chat key，没有 embedding 服务；或 embedding 模型下载受限。
- 回退策略能保证：**链路可跑通、Demo 可复现**；效果差异可以在 README/面试中诚实说明。

---

## 5) 追问与标准回答（可背）

### Q1：你这个项目和普通 RAG 应用有什么不同？
- 普通 RAG 是“应用内功能”；我这里强调 **工具协议化（MCP）+ 编排系统（LangGraph）+ 质量闭环（Verifier）**。
- 工具层可被任何 Agent 复用，Agent 侧只做策略与工作流，这是更偏平台/系统工程的打法。

### Q2：MCP vs OpenAI Function Calling / LangChain Tools 的区别？
- Function calling 更像单模型供应商的调用格式；LangChain Tools 是框架内部抽象。
- **MCP 是跨模型/跨框架的协议层**：Server/Client 解耦，工具可被不同生态复用，更利于工程治理（版本、权限、审计）。

### Q3：为什么用 LangGraph，不直接写一个 while loop？
- while loop 很快变成不可维护的隐式状态机。
- LangGraph 把状态、分支、回退、重试变成显式图结构，利于：
  - 可观测（每一步输入/输出）
  - 可扩展（加 Verifier/并行分支）
  - 可复现调试（节点级重跑）

### Q4：多 Agent 的收益是什么？你怎么避免“无意义堆砌”？
- 收益来自真实需求：质量保证与职责隔离。
- 我不搞“多个 agent 同时聊天”，而是把它落成 **Planner/Executor/Verifier** 三角色，解决：
  - 空检索还胡答
  - 引用不一致
  - 失败回退

### Q5：你怎么做“引用一致性/防幻觉”？
- 最低成本策略：
  1) 强制回答输出 citations（chunk_id/file_path/chunk_index）
  2) Verifier 检查 citations 是否为空、是否来自检索结果
  3) citations 为空 → 二次检索/降级/提示用户补充

### Q6：如果要做成 production，你会补哪些？
- 工具治理：权限/配额/审计日志
- 检索质量：rerank、chunk 策略、eval 套件
- 异步与并发：队列化、超时、取消
- 可靠性：缓存、幂等、任务状态持久化

---

## 6) 八股问答速记（MCP / LangGraph / 多 Agent）

### 6.1 MCP 常见八股
- MCP 的核心组成：Server（提供 tools/resources/prompts）+ Client（发现与调用）+ Transport（stdio/http/sse）。
- Tool 的设计要点：输入输出 schema、错误码/异常、幂等性、超时与可观测。
- 什么时候适合 MCP：能力要跨项目复用、要平台化治理、要接入多个 Agent/IDE。

### 6.2 LangGraph 常见八股
- 为什么叫“图”：节点是处理单元（plan/execute/verify），边是状态流转；可并行、可分支、可回退。
- 状态管理：把对话上下文、选中文档、检索结果、引用等放进 state，避免散落在 prompt。
- 与 LangChain 区别：LangChain 偏组件拼装；LangGraph 强在流程控制/状态机。

### 6.3 多 Agent 常见八股
- 什么时候需要多 Agent：并行、角色隔离、能力异构、质量投票/一致性检查。
- 常见反模式：为了“看起来高级”而拆 agent，导致通信成本>收益。
- 你这里的合理性：Verifier/质量闭环是刚需，Planner/Executor 分离让流程可控。

---

## 7) 你可以反问面试官（体现思考深度）
- 贵司 Agent 系统更偏“应用交付”还是“平台化工具治理”？
- 你们 tool 的治理方式是什么：权限、审计、版本、灰度？
- 你们如何评测 RAG/Agent：离线 eval 套件？线上 A/B？

---

## 8) 个人备忘（上场前 10 秒看一眼）
- 主线：**Agent 系统**（编排 + 质量闭环）
- 差异化锚点：**MCP 协议化工具层**
- 加分点：**LangGraph 显式状态机 + Verifier 防幻觉**
- 工程可信度：**可复现 smoke test + 配置脱敏 + 回退策略**
