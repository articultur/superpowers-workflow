# Superpowers 移植方案 — OpenClaw 复杂任务流程

> 创建时间：2026-03-22
> 状态：全部完成 ✅
> 修订：2026-03-22 18:28 — 文件结构从共享 complex-nodes.jsonl 改为每任务独立目录
> 修订：2026-03-22 18:56 — 增加 OpenClaw Hook `superpowers-task-context`，在 agent:bootstrap 时注入进行中任务状态

---

## 整体架构

```
用户任务
    ↓
[任务复杂度判定]
    ↓
┌─────────────────────────────────────────────┐
│ 简单任务（≤5分钟，单模块）                    │
│                                             │
│ 执行 → 自检输出 → 有问题打回重做（≤2次）      │
│      → 输出给用户 → 节点记录（4条）           │
└─────────────────────────────────────────────┘
    ↓ (复杂)
┌─────────────────────────────────────────────┐
│ 复杂任务（多模块/多场景/需调研）              │
│                                             │
│ Phase 1: 调研                               │
│ Phase 2: 设计方案 → [Human Gate: 设计确认]   │
│ Phase 3: 执行计划 → [Human Gate: 计划确认]  │
│ Phase 4: 执行（Subagent 分派，最多10并行）   │
│         → 两阶段 Review（规格 → 质量）       │
│         → 有问题打回（≤2次）→ 重新 Review   │
│ Phase 5: 汇总输出 → 节点记录（5条/任务）   │
└─────────────────────────────────────────────┘
```

---

## Skill 设计（4个核心）

### Skill 1: `task-classifier`
- 触发：任何用户任务进入时
- 功能：判定复杂度，决定走简单流还是复杂流
- 判定规则：≤5min + 单模块 = 简单；否则 = 复杂

### Skill 2: `simple-task-execution`
- 触发：task-classifier 判定为简单任务时
- 流程：执行 → 自检 → 打回重做（≤2次）→ 交付
- 节点记录：4条/任务

### Skill 3: `complex-task-research`
- 触发：task-classifier 判定为复杂任务时
- 流程：
  - Phase 1: 调研
  - Phase 2: 设计方案 + [Human Gate: 设计确认]
  - Phase 3: 执行计划 + [Human Gate: 计划确认]
  - Phase 4: Subagent 执行 + 两阶段 Review
  - Phase 5: 汇总交付
- 并行规则：最多10个无依赖子任务并行
- 打回规则：每子任务最多2次

### Skill 4: `plan-reviewer`
- 触发：执行计划生成后、开始执行前
- 功能：审查计划完整性、依赖关系、YAGNI

---

## 节点记录格式

```jsonl
{"task_id": "uuid", "type": "simple", "phase": "start", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "done", "output_summary": "...", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "self_check", "result": "pass|fail", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "delivered", "timestamp": "ISO8601"}
```

```jsonl
{"task_id": "uuid", "type": "complex", "phase": "research_start", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "research_done", "summary": "...", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "design_proposed", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "design_approved", "approver": "user", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "plan_generated", "subtask_count": N, "parallel_count": M, "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "plan_reviewed", "reviewer": "plan-reviewer", "result": "approved|revised", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "plan_approved", "approver": "user", "timestamp": "ISO8601"}
{"task_id": "uuid", "subtask_id": "sub_uuid", "type": "complex", "phase": "subtask_dispatched", "timestamp": "ISO8601"}
{"task_id": "uuid", "subtask_id": "sub_uuid", "type": "complex", "phase": "subtask_spec_review", "result": "pass|fail", "rejection_count": N, "timestamp": "ISO8601"}
{"task_id": "uuid", "subtask_id": "sub_uuid", "type": "complex", "phase": "subtask_quality_review", "result": "pass|fail", "rejection_count": N, "timestamp": "ISO8601"}
{"task_id": "uuid", "subtask_id": "sub_uuid", "type": "complex", "phase": "subtask_done", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "all_subtasks_done", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "complex", "phase": "delivered", "timestamp": "ISO8601"}
```

---

## 文件存储结构

```
~/.openclaw/workspace/tasks/
  ├── active-tasks.jsonl          # 进行中任务状态
  ├── violations.jsonl            # 合规违规记录
  ├── weekly-reports/            # 周报目录
  │   └── weekly-violation-report-YYYY-MM-DD.md
  └── {task_id}/                 # 每任务独立目录
      ├── nodes.jsonl             # 节点记录（每任务独立）
      ├── design.md               # 设计文档
      ├── plan.md                 # 执行计划
      └── report.md               # 最终报告
```

---

## 强制实施机制

### OpenClaw Hook（启动时提醒）

**Hook: `superpowers-task-context`**

触发时机：`agent:bootstrap`（每次 agent 启动时）

功能：
- 读取 `active-tasks.jsonl` 中的进行中任务
- 注入任务状态提醒到上下文
- 提醒模型当前进行到哪个 phase
- 提醒遵守 Superpowers 流程规范

实现位置：`~/.openclaw/hooks/superpowers-task-context/`

```typescript
// handler.js 核心逻辑
event.context.bootstrapFiles.push({
  path: 'SUPERPOWERS_TASK_CONTEXT.md',
  content: '📋 进行中任务提醒...',
  virtual: true,
});
```

### Heartbeat 检查（每 2 小时）

新增心跳任务 `complex-task-monitor`：
- 检查进行中任务是否按 phase 顺序推进
- 检查 Human Gate 确认记录是否存在
- 检查每个子任务是否完成两阶段 review
- 发现违规 → 写入 violations.jsonl
- 每周汇总 → 生成 WEEKLY_VIOLATION_REPORT.md

### 合规检查点

```javascript
// Phase 顺序校验
const validPhaseOrder = [
  'research',
  'design_proposed', 'design_approved',
  'plan_generated', 'plan_reviewed', 'plan_approved',
  'subtask_*', 'all_subtasks_done', 'delivered'
];

// 检查点：
// 1. design_approved 前必须有 design_proposed
// 2. plan_approved 前必须有 plan_generated 和 plan_reviewed
// 3. subtask_* 前必须有 plan_approved
// 4. delivered 前必须有 all_subtasks_done
```

---

## 实施计划

| 期次 | 时间 | 内容 | 状态 |
|------|------|------|------|
| **第一期** | 2026-03-22 | task-classifier + simple-task-execution + SOUL.md 规则 | ✅ 已完成 |
| **第二期** | 2026-03-22 | complex-task-research + plan-reviewer + 节点记录系统 | ✅ 已完成 |
| **第三期** | 2026-03-22 | complex-task-monitor heartbeat + 违规记录 + 周报生成 | ✅ 已完成 |

---

## 与 Superpowers 对比

| 维度 | Superpowers | 本方案 |
|------|-------------|--------|
| 目标 | 纯 coding | 多功能协作 |
| Human Gate | 设计 + 收尾 | 设计确认 + 计划确认（分开）|
| 并行上限 | 无明确说明 | 最多 10 个并行 |
| 节点记录 | 无 | 每任务 5 条 phase + 每子任务 4 条 |
| 强制合规 | Skill 自举 | Heartbeat 轮询 + 违规记录 |
| 合规检查 | 无 | violations.jsonl + 周报 |

---

## 待确认事项（实施时需先确认）

1. 节点记录主要用途：合规检查 vs 自我复盘（影响记录详细程度）
2. 任务超时/放弃的处理方式
3. Skill 存储路径：`~/.openclaw/skills/` 还是 `~/.openclaw/workspace/skills/`
