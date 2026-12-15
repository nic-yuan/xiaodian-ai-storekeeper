# Agent 框架 / 编排方案 · 事实底稿（核实日 2026-11-12）

> 核实方式：PyPI / npm / GitHub API 与官方文档、官方博客现场抓取。标注规则：【事实】= 页面原文可见；【推断】= 基于事实的工程判断；「未核实」= 未找到一手来源，不编。正文约 2000 字。

## 1. LangGraph
- 【事实】PyPI 最新 `langgraph 1.2.20`，MIT；硬依赖 `langgraph-checkpoint>=4.3.0`。1.0 于 2025-10-22 发布，官方承诺"直到 2.0 不再有破坏性变更"，三大卖点正是 durable state、内置持久化、一等 HITL（[官方博客](https://www.langchain.com/blog/langchain-langgraph-1dot0)）。
- 【事实】checkpointer 逐步存档、`interrupt()` 暂停等待人工审批后再 resume；官方另有 time travel 概念（基于 checkpoints 回溯），其具体 API 名未逐页核实。
- 【事实】生产案例具名：Uber、LinkedIn、Klarna、JP Morgan、BlackRock、Cisco、Rippling（同博客与 [PyPI](https://pypi.org/project/langgraph/)）。
- 【推断】坑：①checkpoint 表随步数线性膨胀，周级批处理要定 TTL；②"durable"只管编排状态，改价/发采购单这类外部副作用的幂等要自己写；③观测默认引向 LangSmith，自建要另配 OTel。

## 2. OpenAI Agents SDK
- 【事实】`openai-agents 0.24.0`（2026-10-15，PyPI），MIT；核心是 Agents / handoffs / guardrails / human-in-the-loop / Sessions / Tracing，extras 明确提供 `temporal`、`redis`、`sqlalchemy`、`mongodb`、`sandbox`。
- 【事实】Sessions 的定位是"跨 run 的对话历史管理"，不是工作流级状态快照。
- 【推断】强在"单次 run 内多 agent 协作 + 护栏"，弱在长流程；要做双轨反事实重放必须外接 Temporal 或自建事件表。仍是 0.x，接口会动。

## 3. Claude Agent SDK
- 【事实】TS `@anthropic-ai/claude-agent-sdk 0.3.314`、Python `claude-agent-sdk 0.2.175`（均 2026-10-30）；提供 subagents（AgentDefinition）、hooks（PreToolUse/PostToolUse/Stop/SessionStart…）、permissions（allowed_tools、permissionMode=acceptEdits 等）、MCP（mcp_servers）；Python 包捆绑 Claude CLI 2.1.314（[汇总页](https://www.morphllm.com/claude-agent-sdk)，许可证未核实）。
- 【事实】会话用 `session_id` + `resume` 续跑；没有世界状态快照与确定性重放。
- 【推断】坑：每个 wheel 绑死一个 CLI 版本，升级即换行为；0.x 每周多次发版；不适合当确定性主干，适合当受限节点（归因解释、话术、复盘摘要）。

## 4. 其他框架（版本/许可为【事实】，能力为文档摘要）

| 框架 | 版本·日期 | 许可 | 持久化 / 人审 / 回放 |
|---|---|---|---|
| CrewAI | 1.15.40（11-11） | MIT | 角色化 crews + Flows；HITL 与持久化细节未核实，企业能力在商业版 AMP |
| AG2 (AutoGen) | 1.3.1（11-10） | Apache-2.0 | 对话式多 agent，已跟 MCP/A2UI/AG-UI、沙箱扩展；状态持久化要自建（推断） |
| Pydantic AI | 2.68.0（11-11） | MIT | 最完整：官方 durable execution 适配 Temporal/DBOS/Prefect/Restate/Airflow/Azure，另有 deferred tools、RequestInput 审批、step persistence（[docs](https://pydantic.dev/docs/ai/capabilities/durable_execution/overview/)） |
| Google ADK | 2.11.0（10-02） | Apache-2.0 | Workflow 图引擎（routing/loop/state/HITL/tool confirmation），mcp、a2a 为 extras，内建 OTel（[PyPI](https://pypi.org/pypi/google-adk/2.11.0/json)） |
| LlamaIndex Workflows | 未核实 | 未核实 | 官方有 durable workflows、HITL 章节；生态偏 RAG |
| Mastra | CLI 1.38.0 / core 1.82.0 | Apache-2.0 | TS 栈、Node≥22.13；workflow 挂起/恢复存在（推断） |

## 5. 低代码编排（Dify / Coze / n8n）
- 【事实】Dify 是"Apache 2.0 + 附加条件"，ScanCode 归类为 Commercial：未经书面授权**不得用于多租户环境**，前端不得去 LOGO 与版权（[LicenseDB](https://scancode-licensedb.aboutcode.org/dify-exception-apache-2.0.html)）。与"未来多店多租户"直接冲突。
- 【事实】n8n 自托管用 Sustainable Use License：可自用、可替客户搭，但不得"托管 n8n 让客户自己建流程"、不得 fork 做自动化产品、去品牌要企业版（[官方 FAQ](https://docs.n8n.io/n8n-community-license/community-license/license-faq.md)）。
- Coze Studio 2025 年开源、Apache 2.0（媒体报道，商用细则未核实）。
- 【推断】共性坑：确定性计算被塞进节点/代码块，难做 SQL 复算与版本化；长任务靠等待节点，回放只能翻执行日志，撑不起"同种子双轨重放"。定位应是取数与通知的胶水，不是决策主干。

## 6. 持久化执行（Temporal / Restate）
- 【事实】Temporal 服务端 MIT、24.3k stars（GitHub API）；模型是事件历史 + 确定性重放，Workflow 代码必须确定性、副作用放 Activity，人工审批用 signal/update 实现。
- 【事实】Restate v1.8.1（2026-10-21），主打轻量 durable execution（Virtual Object / awakeable）；许可未核实。
- 【推断】代价：学习曲线 + 自托管运维（PG/Cassandra + 集群）、存量代码要"Workflow 化"（约 1–2 周才顺）、版本演进要处理 determinism versioning。收益是"每次决策都可回放"成为架构属性而非补丁。

## 7. MCP / A2A（2026 现状）
- 【事实】MCP 与 A2A 都是 Linux Foundation 项目；A2A 1.0 已宣布为稳定规范（2026-04），150+ 组织支持，微软 Azure AI Foundry / Copilot Studio、AWS Bedrock AgentCore 已内建，SDK 覆盖 Python/JS/Java/Go/.NET（[LF 新闻稿](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year)）。
- 【事实】分工互补：MCP = agent 接工具与数据；A2A = agent 与 agent 跨边界协作。
- 【推断】MCP 已是事实标准，POS/ERP 适配优先做成 MCP server；A2A 对单店阶段是过度设计，等多租户再说。

## 8. 可观测与评测
- 【事实】OTel semconv 1.45.0 已有 `gen_ai.*` 属性注册表，并新增 `mcp.*`；GenAI 各信号成熟度不一（部分仍 development，逐条未核实）（[semconv](https://opentelemetry.io/docs/specs/semconv/gen-ai/)）。
- 【事实】Langfuse v4.78.0（2026-11-10）可自托管；LangSmith 是 LangChain 商业平台（有免费档，具体价未核实）；Braintrust 为商业 SaaS（定价未核实）。
- 【推断】成本敏感又要回放：自托管 Langfuse 存 trace，把"数字正确性"写成 SQL 断言跑在 CI 里，比先买 SaaS 评测划算。

## 给单人小团队的 3 条选型建议
1. **主干选 Temporal（或 LangGraph 1.2 + Postgres checkpointer），LLM 只做节点内"提议"**：所有数字在 Activity/纯函数里算，落 `metric_snapshot` 表（含 run_id、seed、SQL 指纹），LLM 输出只允许引用行 id。"必须可 SQL 复算"与"同种子双轨重放"因此是架构属性，不靠 prompt 自觉。
2. **6 周 Demo 别用低代码平台**：Dify 的多租户条款、n8n 的 SUL 会在多店时变成法务问题，而它们的执行日志撑不起回放。二选一：要现成 HITL 图与状态历史选 LangGraph；要 Python 类型安全 + 现成 Temporal/Restate 适配选 Pydantic AI 2.x。
3. **护栏写在 agent 之外**：预算/价格带/毛利红线做成纯函数 + DB 约束（CHECK/触发器），高风险动作走"待审批表 + 状态机 + 反向冲销"，agent 只能提交提案。Claude Agent SDK 的 hooks、LangGraph 的 `interrupt()` 只是审批入口，真正的护栏在 DB 层。

---
**最深的一个坑**：把"durable execution"当成"可回放"就错了——框架保证的是执行不丢、能续跑；要"同随机种子双轨反事实重放"，必须自己设计世界状态快照表与种子注入点，框架只提供重放的容器。
