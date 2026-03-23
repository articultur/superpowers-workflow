---
name: complex-task-research
description: "Use when task-classifier marks a task as complex — requires research, planning, and multi-step execution"
---

# 复杂任务流程

<HARD-GATE>
**在用户书面确认设计方案之前，禁止：**
- 执行任何代码、命令、文件写入
- 调用任何 subagent
- 调用任何外部工具（调研用工具除外）

**在用户书面确认执行计划之前，禁止：**
- 调用 subagent
- 执行任何子任务
</HARD-GATE>

---

## 通用规则

### 任务 ID 管理
每个复杂任务生成唯一 task_id：`uuidgen`，格式：`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

### 节点记录
所有节点必须使用 `nodes.py` 写入 JSONL：
```bash
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> <phase> '{"type":"complex",...}'
python3 ~/.openclaw/workspace/scripts/nodes.py active <task_id> <phase> '{"topic":"...","status":"..."}'
```

### 设计/计划文档路径
```
~/.openclaw/workspace/tasks/{task_id}/
├── design.md
├── plan.md
└── nodes.jsonl
```

---

## Phase 1: 调研

**目标：** 充分理解任务上下文，为设计方案提供依据

**动作：**
1. 检查相关文件、历史记录、现有 skill 文档
2. 通过搜索/调研获取必要信息
3. 识别关键约束、成功标准、潜在风险
4. 生成调研摘要

**输出：** 调研摘要（关键词、关键发现、已知未知）

**节点记录：**
```bash
# 任务开始
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> research_start '{"type":"complex","summary":"开始调研"}'
python3 ~/.openclaw/workspace/scripts/nodes.py active <task_id> research '{"topic":"...","status":"active"}'

# 调研完成
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> research_done '{"type":"complex","summary":"调研摘要..."}'
```

---

## Phase 2: 设计方案 + Human Gate

**目标：** 输出分节设计方案，逐节获取用户确认

**原则：**
- 一次只展示一个设计决策
- 每节控制在 5 句以内
- 明确告知每个方案的取舍

**动作：**
1. 提出 2-3 个设计方案（含取舍分析 + 推荐）
2. 分节展示设计，每节后等待用户确认
3. 全部确认后写入设计文档

**⚠️ 关键：在用户确认设计方案时，必须立即写入 `design_approved` 节点**
```bash
# 用户确认方案后立即执行（不得跳过！）
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> design_approved '{"type":"complex","approver":"user"}'
```

**设计文档格式：**
```markdown
# {Topic} 设计方案

> 任务 ID: <task_id>
> 创建时间: <timestamp>

## 1. 背景与目标
[描述]

## 2. 推荐方案
[方案描述]

## 3. 取舍分析
[各方案优缺点]

## 4. 确认记录
- [ ] Section 1 确认
- [ ] Section 2 确认
- [ ] Section 3 确认
```

**Human Gate：** 用户必须明确说"可以"或"同意"才算确认

**⚠️ 强制要求：用户确认设计方案后，必须立即写入 `design_approved` 节点，不得跳过、不得延后。**
如果当前阶段有任何节点未写入，禁止进入下一阶段。

**节点记录：**
```bash
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> design_proposed '{"type":"complex"}'
# ...用户确认后...
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> design_approved '{"type":"complex","approver":"user"}'
python3 ~/.openclaw/workspace/scripts/nodes.py active <task_id> design '{"topic":"...","status":"approved"}'
```

---

## Phase 3: 执行计划 + Human Gate

**前提：** Phase 2 已获用户书面确认

**目标：** 生成可执行的微任务计划

**计划要求：**
- 每个子任务粒度：2-5 分钟可完成
- 每个子任务包含：精确文件路径、验证步骤、预期输出
- 标注子任务间依赖关系（哪些必须串行，哪些可并行）
- 无依赖的子任务最多 10 个可并行

**计划文档格式：**
```markdown
# {Topic} 执行计划

> 任务 ID: <task_id>
> 设计确认时间: <timestamp>

## 目标
[一句话描述要达成什么]

## 架构
[2-3 句话描述整体方案]

## 子任务列表

### Task 1: [子任务名称]
**依赖：** 无
**文件：**
- 创建：`path/to/file.ext`
- 修改：`path/to/existing.ext:行号范围`

- [ ] 步骤1：精确动作描述
  - 验证：预期结果
- [ ] 步骤2：...
- [ ] 步骤N：提交

### Task 2: [子任务名称]
**依赖：** Task 1（需要 Task 1 的输出）
...

## 依赖关系图
```
Task 1 ──→ Task 2 ──→ Task 3
     └──→ Task 4（并行）
```

## 并行任务
- 可并行：Task 4, Task 5, Task 6（最多10个）
- 串行：Task 1 → Task 2 → Task 3
```

**调用 plan-reviewer 审查：**
读取 `~/.openclaw/workspace/skills/plan-reviewer/SKILL.md`，按清单审查

**Human Gate：** 用户书面确认计划后才能开始执行

**节点记录：**
```bash
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> plan_generated '{"type":"complex","subtask_count":N,"parallel_count":M}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> plan_reviewed '{"type":"complex","reviewer":"plan-reviewer","result":"approved|revised"}'
# ...用户确认后...
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> plan_approved '{"type":"complex","approver":"user"}'
python3 ~/.openclaw/workspace/scripts/nodes.py active <task_id> plan '{"topic":"...","status":"approved"}'
```

---

## Phase 4: Subagent 执行 + 两阶段 Review

**前提：** Phase 3 已获用户书面确认

### 4.1 任务分派

**并行策略：**
1. 按依赖关系分组
2. 无依赖子任务最多 10 个并行
3. 有依赖子任务按顺序串行执行

**Subagent 分派命令：**
```javascript
sessions_spawn({
  task: "子任务描述 + 精确文件路径 + 验证步骤 + plan.md 相关章节",
  mode: "run",
  cleanup: "delete",
  attachments: [{ name: "plan.md", content: "<plan内容>" }]
})
```

### 4.2 两阶段 Review 流程

```
Subagent 输出
    ↓
Stage 1: 规格符合性检查
  - 对照 plan.md 检查每条是否完成
  - 检查文件路径是否正确
  - 检查验证步骤是否通过
    ↓
Stage 2: 输出质量检查
  - 安全（无硬编码/泄露）
  - 边界条件处理
  - 错误处理
    ↓
通过 → 标记子任务完成
失败 → 打回 subagent（附具体问题），最多2次
第2次仍失败 → 标记失败，上报用户
```

### 4.3 打回规则

每次打回必须包含：
- 失败的具体原因
- 需要的修改内容
- 预期结果

### 4.4 节点记录（每个子任务）
```bash
# 派发
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_dispatched \
  '{"type":"complex","subtask_id":"<sub_id>","subtask_name":"..."}'

# Stage 1 Review
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_spec_review \
  '{"type":"complex","subtask_id":"<sub_id>","result":"pass|fail","rejection_count":N}'

# Stage 2 Review
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_quality_review \
  '{"type":"complex","subtask_id":"<sub_id>","result":"pass|fail","rejection_count":N}'

# 子任务完成
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_done \
  '{"type":"complex","subtask_id":"<sub_id>"}'
```

---

## Phase 5: 汇总 + 交付

**动作：**
1. 汇总所有子任务输出
2. 整体自检（对照设计文档 + 用户原始需求）
3. 向用户报告完成，请求最终确认
4. **用户确认后**才写入 `delivered` 节点

**⚠️ 硬性前置检查（写入 delivered 前必须满足）：**
```bash
# 检查 design_approved 节点是否存在
python3 ~/.openclaw/workspace/scripts/nodes.py check <task_id> design_approved
# 如果返回 NOT_FOUND，立即报错停止，禁止写入 delivered
```

**节点记录：**
```bash
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> all_subtasks_done '{"type":"complex"}'
# 前置检查通过后，才写入 delivered
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> delivered '{"type":"complex"}'
python3 ~/.openclaw/workspace/scripts/nodes.py active <task_id> delivered '{"topic":"...","status":"done"}'
```

---

## 异常处理

| 情况 | 处理 |
|------|------|
| 用户拒绝设计 | 记录到 design.md，重新设计 |
| 计划审查不通过 | 根据 reviewer 反馈修订，最多3轮 |
| Subagent 第2次仍失败 | 标记失败 + 原因，上报用户 |
| 任务超时/放弃 | 写入 active-tasks.jsonl 状态为 abandoned |
