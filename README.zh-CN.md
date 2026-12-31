# Parallel Orchestration（多 Agent 渐进式并行编排）

[English](README.md) | 简体中文

一个轻量、单跳渐进加载的 **Antigravity 插件**（同时兼容开放 [Agent Skills](https://agentskills.io/) 规范），为编码与知识工作 Agent 补齐**多 Agent 并行路由、原生 Plan-to-Wave 分波次派发、并发写安全隔离与防连坐只读批量扇出**能力——不重复造轮子，也不把常驻上下文撑爆。

---

## 为什么做这个插件？

Antigravity 等现代 Agent 平台已经自带了非常强的底层积木（Subagents、Dynamic Workflows、原生 Plan Artifact、Orchestrator 模式、`/boost`、`/swarm`、`/teamwork`），但在日常实战中依然高频踩 4 个坑：

1. **路由方差大**：遇到可拆分的宽任务不敢并（串行慢吞吞）；遇到 2 分钟小任务又瞎开子代理，白交**冷启动税（Cold-Start Tax）**。
2. **默认全继承旗舰模型烧配额**：子代理默认 `inherit` 主模型，哪怕只是机械扫文件或批量只读审计也在跑高配思考模型。
3. **并发写代码高危隐患**：多子代理互踩共享配置/lockfile、并发抢构建缓存锁、在非 Git 仓库（如 `$HOME`）误开 `branch`/`share`、或误用阅后即焚的 `run_workflow` 临时工作区导致改动丢失。
4. **跨切片集成盲区**：各切片单测全绿、简单联调也全绿，却在跨切片边界（如时间戳归一化 vs 字典序排序、导入风格不一致）翻车。

**Parallel Orchestration** 遵循五步工作法，只补最薄的 **20% 中间编排与护栏层**，其余 80% 直接路由复用平台原生能力与你已装的专用 Skill。

---

## 架构设计与决策树

- **两层单跳渐进加载**：
  1. `rules/AGENTS.md`（约 700 字节常驻指针）负责准入门禁，普通小任务零额外读取；
  2. `skills/parallel-orchestration/SKILL.md`（约 105 行单文件）命中并行时 **1 轮 `read_file` 拿齐全部规程**，消除多跳 `references/` 带来的额外往返延迟。
- **与 Orchestrator 模式叠加互补**：日常约 70% 强关联跨文件开发直接用原生 **Orchestrator**（强 Planner + 快 Executor，单会话热上下文、零冷启动税）；剩下约 30% 真正能平行拆开或跨阶段推进的任务，由本插件自动编排。

```mermaid
flowchart TD
    Start["收到任务 / 需求"] --> Q1{"目标、范围、风险与计费是否已对齐?"}
    Q1 -- "否" --> Align["先摸底对齐选项 (复杂需求可建议 /plan 或 /grill-me)"]
    Q1 -- "是" --> Q2{"能否拆出 >=2 个独立重切片或依赖波次?"}
    Q2 -- "否: 小改动/强耦合/2分钟内" --> Single{"任务形态?"}
    Single -- "小任务 / 多文件只读" --> L0["L0: 主线程 + 同轮多工具并发"]
    Single -- "强关联多文件持续开发" --> Orch["主线程推进 (建议开启 Orchestrator 模式)"]
    Single -- "极难单点 Bug / 竞态 / 算法" --> Boost["主动建议切 /boost"]

    Q2 -- "是" --> Q3{"是否命中已装专用 Skill 或原生重武器?"}
    Q3 -- "广度调研 / 分支代码审查" --> Reuse["直接复用已装 Skill (deep-research / code-review)"]
    Q3 -- "需子代理彼此实时协商" --> Swarm["主动建议切 /swarm (绝不擅自启动)"]
    Q3 -- "跨天多里程碑重型迁移" --> TW["主动建议切 /teamwork"]

    Q3 -- "常规/跨领域并行编排" --> Q4{"执行层级?"}
    Q4 -- "2-5 个清晰独立切片" --> L1["L1: 同轮并发 invoke_subagent (读+写+自测打包)"]
    Q4 -- "6+ 项同构只读审计" --> L2["L2: run_workflow (flash + 动态预算 + 故障防连坐)"]
    Q4 -- "跨阶段有先后依赖波次" --> Wave["Plan-to-Wave: 复用原生 plan.md -> 停顿审批 -> 指针派发 -> 每波合入 -> 独立终审"]
```

---

## 安装方式

### 方式一：Antigravity 一条命令直装（推荐）

自动同时启用极简路由规则（`rules/AGENTS.md`）与渐进式 Skill（`skills/parallel-orchestration/SKILL.md`），无需手动修改个人 `GEMINI.md`：

```bash
agy plugin install https://github.com/SUNRNEHUI/parallel-orchestration
```

随时可通过 `/plugin` 或 `agy plugin disable parallel-orchestration` 一键停用或卸载。

### 方式二：手动安装 / 跨工具 Agent Skills 复用

将 `skills/parallel-orchestration/` 复制到对应技能目录即可：

- **Antigravity（App + CLI + IDE）**：`~/.gemini/config/skills/parallel-orchestration/`
- **通用 Agent Skills**：`~/.agents/skills/parallel-orchestration/` 或 `<项目根目录>/.agents/skills/parallel-orchestration/`

按需将 [`rules/AGENTS.md`](rules/AGENTS.md) 中的精简路由条文加入你的全局 `GEMINI.md` / `AGENTS.md`。

---

## 端到端实测验证的核心机制

`SKILL.md` 中的每条护栏均已在隔离沙箱中完成端到端实跑验证：

| 验证机制 | 实测数据与结论 |
| :--- | :--- |
| **认知难度模型分级**（`flash` vs `inherit`） | 清晰切片走 `flash` 约 **18 秒**完成（8/8 单测通过）；深边界切片走 `inherit` 约 **1 分 45 秒**（11/11 单测通过），实证常规切片降档可提速 ~5 倍同时保住核心切片深度。 |
| **L2 `run_workflow` 故障防连坐 + 动态预算** | 6 项只读扇出中向第 6 项真实注入 `WorkflowError`，总耗时仅 **6 秒**（含缓存共约 89k tokens），`safe_check` 成功隔离异常，**其余 5 路 0 连坐取消**。 |
| **强约束 `enum` 输出** | 将 `status` 锁死为 `["ok", "warn", "error"]`，彻底消除多路子代理各自吐出 `success`/`done`/`complete` 等同义词的聚合漂移。 |
| **Final Wave 独立对抗审查** | 在两切片 19/19 单测与联调 21/21 全绿的情况下，仍精准抓出跨切片高危时间戳排序错乱与导入风格分裂，实证 **Wave Gate 风险交叉核对 + 干净上下文终审**不可或缺。 |
| **工作区与写入安全红线** | 明确禁止在 `$HOME`、`/` 或非独立 Git 仓库目录启用 `Workspace="share"|"branch"`，并严禁将阅后即焚的 `run_workflow` 用于通用隔离改代码。 |

---

## 本地校验

运行自带的静态合规、预算、Python 骨架 AST 与隐私脱敏扫描：

```bash
python3 scripts/validate.py
```

如已安装 Antigravity CLI，可同步执行官方严格插件校验：

```bash
agy plugin validate --strict .
```

---

## 开源协议

[MIT](LICENSE)
