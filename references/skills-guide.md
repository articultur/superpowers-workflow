# Superpowers Workflow — Skills Reference

## Overview

4 core skills + 1 deployment skill. Each skill has a specific trigger and purpose.

---

## Skill 1: `task-classifier`

**Location:** `~/.openclaw/workspace/skills/task-classifier/SKILL.md`

**Trigger:** Every user task — must activate first before any execution

**Purpose:** Classify task as simple or complex

**Decision rules:**
```
Simple (all must be true):
  □ ≤5 minutes to complete
  □ Single module / system
  □ No research needed

Complex (any one is true):
  □ Multi-module / multi-system
  □ Requires research (web search, data gathering)
  □ Contains 2+ independent subtasks
  □ Output needs multi-source aggregation
```

**Output:** Must explicitly tell user which flow will be used:
- Simple: "这是简单任务，直接执行"
- Complex: "这是复杂任务，需要：调研 → 设计 → 计划 → 执行"

**Then triggers:** `simple-task-execution` or `complex-task-research`

---

## Skill 2: `simple-task-execution`

**Location:** `~/.openclaw/workspace/skills/simple-task-execution/SKILL.md`

**Trigger:** When task-classifier marks task as simple

**Workflow:**
```
1. Execute task directly (no extra research)
2. Self-check output against user requirements
   - All requirements covered?
   - No obvious errors?
   - Ready to use?
   If fail → Re-execute (max 2x)
3. Deliver to user
4. Record 4 nodes:
   - start
   - done (with output_summary)
   - self_check (with result: pass|fail)
   - delivered
```

**Node recording:**
```bash
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> <phase> '{"type":"simple",...}'
```

**If user rejects output 3 times → upgrade to complex task flow**

---

## Skill 3: `complex-task-research`

**Location:** `~/.openclaw/workspace/skills/complex-task-research/SKILL.md`

**Trigger:** When task-classifier marks task as complex

**This is the core workflow skill.** Contains all 5 phases.

### Phase 1: Research
- Check relevant files, docs, history
- Gather data via web search / tools
- Output: Research summary

**Nodes:** `research_start` → `research_done`

### Phase 2: Design + Human Gate
- Propose 2-3 options with tradeoffs + recommendation
- Present in sections, get approval per section
- Save to `design.md`

**<HARD-GATE>**: No execution until user approves design

**Nodes:** `design_proposed` → `design_approved` (write immediately on user approval!)

### Phase 3: Plan + Human Gate
- Generate micro-task plan (2-5 min per task)
- Label dependencies (which can run parallel, max 10)
- Call `plan-reviewer` skill for review
- Present plan to user

**<HARD-GATE>**: No subagent dispatch until user approves plan

**Nodes:** `plan_generated` → `plan_reviewed` → `plan_approved`

### Phase 4: Execute (Subagent Dispatch)
- Parse plan, group by dependency
- Dispatch independent tasks (max 10 parallel)
- For each subtask:
  1. Dispatch subagent
  2. Stage 1: Spec compliance review
  3. Stage 2: Quality review
  4. If fail → Reject with specific feedback (max 2x)
  5. If still fail → Mark as failed, report to user

**Nodes per subtask:**
```
subtask_dispatched → subtask_spec_review → subtask_quality_review → subtask_done
```

### Phase 5: Aggregate & Deliver
- Combine all subtask outputs
- Self-check against design + user requirements
- Deliver to user

**Nodes:** `all_subtasks_done` → `delivered`

---

## Skill 4: `plan-reviewer`

**Location:** `~/.openclaw/workspace/skills/plan-reviewer/SKILL.md`

**Trigger:** After plan is generated, before user approval

**Purpose:** Review plan completeness and quality

**Checklist:**
- [ ] Each subtask has exact file paths
- [ ] Each subtask has verification steps (how to confirm done)
- [ ] Each subtask has expected output description
- [ ] Dependencies are labeled (no circular deps)
- [ ] Parallel tasks ≤10
- [ ] No missing subtasks (vs design doc)
- [ ] No YAGNI (You Aren't Gonna Need It) items
- [ ] No irreversible operations without backup

**Output format:**
```
## 计划审查结果：通过 ✓
| 项目 | 结果 |
|------|------|
| 子任务总数 | N |
| 可并行数量 | M |
| 依赖链深度 | D |
| YAGNI 风险 | 低/中/高 |

--or--

## 计划审查结果：不通过 ✗
问题：
1. [具体问题]
修复建议：
1. [建议]
```

**Review limit:** Max 3 rounds. After 3 failed reviews → report to user for decision.

---

## Skill 5: `superpowers-workflow` (Meta-Skill)

**Location:** `~/.openclaw/workspace/skills/superpowers-workflow/SKILL.md`

**Trigger:**
- User says "deploy superpowers" / "安装超级能力"
- User asks to set up the task workflow
- User wants to understand the system architecture

**Purpose:** Guide deployment of the Superpowers workflow to OpenClaw instances

**Actions:**
1. Run `deploy.py` for automated installation
2. Or guide through manual deployment steps
3. Verify installation with test tasks

---

## Node Recording Command Reference

```bash
# Simple task nodes
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> start '{"type":"simple"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> done '{"type":"simple","output_summary":"..."}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> self_check '{"type":"simple","result":"pass"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> delivered '{"type":"simple"}'

# Complex task nodes
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> research_start '{"type":"complex"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> research_done '{"type":"complex","summary":"..."}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> design_proposed '{"type":"complex"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> design_approved '{"type":"complex","approver":"user"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> plan_generated '{"type":"complex","subtask_count":N,"parallel_count":M}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> plan_reviewed '{"type":"complex","reviewer":"plan-reviewer","result":"approved"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> plan_approved '{"type":"complex","approver":"user"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_dispatched '{"type":"complex","subtask_id":"sub-001"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_spec_review '{"type":"complex","subtask_id":"sub-001","result":"pass"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_quality_review '{"type":"complex","subtask_id":"sub-001","result":"pass"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> subtask_done '{"type":"complex","subtask_id":"sub-001"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> all_subtasks_done '{"type":"complex"}'
python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> delivered '{"type":"complex"}'

# Active task tracking
python3 ~/.openclaw/workspace/scripts/nodes.py active <task_id> <phase> '{"topic":"...","status":"active"}'

# Violation logging
python3 ~/.openclaw/workspace/scripts/nodes.py violation <task_id> <phase> '{"violation":"..."}'
```
