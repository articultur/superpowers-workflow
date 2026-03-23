# Superpowers Workflow — Constraint Mechanisms

## Why Constraints Are Needed

Large language models tend to:
- Jump to implementation before understanding requirements
- Skip verification steps
- Make assumptions without checking with humans
- Execute multiple steps in parallel without proper sequencing

Superpowers uses **7 constraint layers** to enforce disciplined execution.

---

## Layer 0: OpenClaw Hook (Bootstrap Reminder)

**Location:** `~/.openclaw/hooks/superpowers-task-context/handler.js`

**Trigger:** `agent:bootstrap` (every time the agent starts)

**How it works:** Reads `active-tasks.jsonl` and injects a reminder of ongoing complex tasks into the context. This reminds the model of:
- Whether there are active complex tasks in progress
- Which phase each task is at
- Workflow compliance requirements

**Example injected reminder:**
```
📋 进行中任务：
- 任务 #550e8400... | 主题: 美股暴跌调研
  当前阶段: Phase 4 (执行中)

⚠️ 提醒：
- 复杂任务需在设计方案确认后才能执行
- 每 phase 完成后记录节点
```

**Enforcement strength:** Medium — reminder only, but ensures model always sees task context.

---

## Layer 1: SOUL.md Behavioral Rules (Top-Level)

**Location:** `~/.openclaw/workspace/SOUL.md`

**Constraints:**
```markdown
### 任务复杂度判定
- 任何任务进入时，必须先调用 task-classifier 判定复杂度

### 复杂任务强制流程（HARD-GATE）
1. 设计方案未获用户书面确认 → 不执行任何操作
2. 执行计划未获用户书面确认 → 不调用 subagent
3. 子任务完成后必须两阶段 review → 才能进入下一子任务
```

**How it works:** SOUL.md is loaded at every session start. Rules are behavioral obligations the model must follow. Violations are self-evident (model knows it's breaking its own rules).

**Enforcement strength:** Medium — relies on model's self-awareness.

---

## Layer 2: Skills (Workflow Triggers + HARD-GATE)

**Skills:** `task-classifier`, `simple-task-execution`, `complex-task-research`, `plan-reviewer`

**How it works:** When a skill is referenced or matches the task description, the model reads the SKILL.md and follows its workflow. Skills have `<HARD-GATE>` blocks that physically prevent execution until conditions are met.

**Example HARD-GATE:**
```markdown
<HARD-GATE>
在用户书面确认设计方案之前，禁止：
- 执行任何代码、命令、文件写入
- 调用任何 subagent
- 调用任何外部工具（调研用工具除外）
</HARD-GATE>
```

**Enforcement strength:** High — requires explicit skill activation, gate blocks cannot be bypassed without removing them.

---

## Layer 3: Node Recording (Process Traceability)

**Utility:** `~/.openclaw/workspace/scripts/nodes.py`

**How it works:** Each phase must call `nodes.py` to write a record:
```bash
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> <phase> '{...}'
```

**If a phase is skipped, there will be no corresponding node record.**

**Enforcement strength:** Medium — model must actively remember to call nodes.py.

---

## Layer 4: Heartbeat Monitor (Background Guardian)

**Script:** `~/.openclaw/workspace/scripts/complex-task-monitor.py`

**Schedule:** Every 2 hours via cron

**Checks:**
1. **Phase order** — Each task must follow valid phase sequence
2. **Human Gate presence** — `design_approved` and `plan_approved` must exist
3. **Two-stage review** — Each subtask must have `spec_review` and `quality_review`
4. **Node completeness** — All required nodes must be present

**On violation:**
```json
{"task_id": "...", "phase": "...", "violation": "...", "timestamp": "ISO8601"}
```

**Enforcement strength:** High — automated check runs regardless of model behavior in conversation.

---

## Layer 5: Weekly Violation Report (Learning Loop)

**Script:** `~/.openclaw/workspace/scripts/weekly-violation-report.py`

**Schedule:** Every Sunday at 20:00 (Asia/Shanghai)

**Analysis:**
- Count violations by type
- Identify high-frequency patterns (≥2x, or Human Gate issues ≥1x)
- Generate specific improvement recommendations

**Actions:**
| Priority | Pattern | Action |
|----------|---------|--------|
| 🔴 HIGH | Human Gate missing | Immediately update skill to add node writing step |
| 🟡 MEDIUM | Repeated review failures | Update plan-reviewer skill |
| 🟢 LOW | Other | Log to learning notes |

**Enforcement strength:** Medium — learns from patterns and updates skills proactively.

---

## Layer 6: Human Gates (Manual Verification)

**Locations:** Phase 2 (Design) and Phase 3 (Plan)

**How it works:**
1. Model presents design/plan to user
2. User must explicitly approve ("可以" / "同意" / "go")
3. Model writes `design_approved` / `plan_approved` node ONLY AFTER user approval

**Why separate gates?**
- Design gate: Ensures correct direction before planning effort
- Plan gate: Ensures executable plan before resource commitment

**Enforcement strength:** Very High — requires human action.

---

## Constraint Priority Matrix

| Layer | Constraint | Prevents | When | Strength |
|-------|-----------|----------|------|----------|
| 0 | Hook reminder | Forgetting active tasks | Session start | Medium |
| 1 | SOUL.md rules | Skipping task classification | Always | Medium |
| 2 | Skills + HARD-GATE | Execution before approval | Phase 2, 3 | Very High |
| 3 | Node recording | Skipping phases | Always | Medium |
| 4 | Heartbeat monitor | Undetected violations | Every 2h | High |
| 5 | Weekly report | Repeated violations | Weekly | Medium |
| 6 | Human Gates | Starting without user sign-off | Phase 2, 3 | Very High |

---

## Common Violation Patterns

| Violation | Root Cause | Prevention |
|-----------|-----------|------------|
| `design_approved` node missing | Model forgot to write after user approval | Add explicit node write step in skill |
| Phase order wrong | Model jumped ahead | HARD-GATE block |
| Subtask skipped review | Model thought output was good enough | Two-stage review mandatory |
| Task not classified | User task seemed simple | Default to complex rule |

---

## How Violations Are Detected

The `complex-task-monitor.py` checks:

```python
# Phase sequence validation
valid_order = [
    'research_start', 'research_done',
    'design_proposed', 'design_approved',
    'plan_generated', 'plan_reviewed', 'plan_approved',
    'subtask_dispatched', 'subtask_spec_review',
    'subtask_quality_review', 'subtask_done',
    'all_subtasks_done', 'delivered'
]

# Human Gate check
HUMAN_GATE_PHASES = {
    'design_approved': 'design_proposed',
    'plan_approved': ['plan_generated', 'plan_reviewed']
}
```

Any deviation from these rules is logged as a violation.
