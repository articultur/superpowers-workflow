---
name: superpowers-workflow
description: "Deploy or use the Superpowers workflow system for OpenClaw. Use when: (1) Setting up the Superpowers workflow on a new OpenClaw instance, (2) A user asks to 'deploy superpowers', 'setup task workflow', or 'install complex task flow', (3) Running complex tasks that require research → design → plan → execute → review cycles. This skill contains the complete deployment automation and workflow execution guide."
---

# Superpowers Workflow — Deployment & Usage Guide

## Overview

Superpowers is a **complex task workflow system** for OpenClaw that enforces structured execution: research → design → plan → execute → review. It uses 5 layers of constraint to ensure the model follows the process.

**What it does:**
- Classifies tasks as simple (≤5min) or complex (multi-module/research)
- Enforces human gates before design and plan phases
- Uses subagents for parallel execution with two-stage review
- Records all nodes for compliance tracking
- Weekly violation reports + self-improvement

**When to use this skill:**
- User says "帮我做一个调研任务" / "调研一下..."
- User says "deploy superpowers" / "安装超级能力工作流"
- Any task that requires multi-source research + analysis
- Complex tasks with multiple independent subtasks

---

## Deployment (One-Click Install)

### Automated Deployment

Run the deploy script:

```bash
python3 ~/.openclaw/workspace/skills/superpowers-workflow/scripts/deploy.py
```

This will:
1. Create skill directories
2. Copy all skill files and scripts
3. Update SOUL.md with task rules
4. Configure cron jobs (complex-task-monitor every 2h, weekly report every Sunday 20:00)
5. Create tasks directory structure
6. Run verification tests

### Manual Deployment (Alternative)

If automated deploy fails, follow steps in `references/deployment-steps.md`.

---

## Architecture

See `references/architecture.md` for complete diagrams.

**Two task flows:**

```
Simple (≤5min): Execute → Self-check → Deliver → Node record (4 nodes)

Complex:
  Phase 1: Research
  Phase 2: Design → [HUMAN GATE: user approves]
  Phase 3: Plan → [HUMAN GATE: user approves]
  Phase 4: Subagent execution (max 10 parallel) → Two-stage review per task
  Phase 5: Aggregate → Deliver → Node records (13+ nodes)
```

**7 constraint layers:**
0. OpenClaw Hook — `superpowers-task-context` (session start reminder)
1. SOUL.md rules — behavioral constraints
2. Skills + HARD-GATE — workflow triggers with execution locks
3. Node recording — process trace to nodes.jsonl
4. Heartbeat monitor — every 2h compliance check
5. Weekly report — pattern analysis + skill updates
6. Human Gates — manual verification at Phase 2 & 3

---

## Skills Reference

| Skill | Trigger | Purpose |
|-------|---------|---------|
| `task-classifier` | Every task | Classify simple vs complex |
| `simple-task-execution` | Simple tasks | Execute → self-check → deliver |
| `complex-task-research` | Complex tasks | Full 5-phase workflow |
| `plan-reviewer` | After plan generation | Review plan completeness |

See `references/skills-guide.md` for detailed skill documentation.

---

## Constraint Mechanisms

See `references/constraints.md` for detailed explanation.

**7 constraint layers prevent model from skipping steps:**

0. **OpenClaw Hook** — `superpowers-task-context` 启动时注入进行中任务状态
1. **SOUL.md rules** — 行为准则（复杂度判定 + 强制流程）
2. **Skills + HARD-GATE** — 工作流触发 + 执行锁
3. **Node recording** — 每阶段写入 nodes.jsonl
4. **Heartbeat monitor** — 每2小时合规检查
5. **Weekly report** — 模式分析 + Skill 更新
6. **Human Gates** — Phase 2 & 3 需用户手动确认

---

## File Structure

```
~/.openclaw/
├── hooks/
│   └── superpowers-task-context/  # Hook: 启动时注入任务状态
│       ├── HOOK.md
│       └── handler.js
├── skills/
│   ├── task-classifier/SKILL.md
│   ├── simple-task-execution/SKILL.md
│   ├── complex-task-research/SKILL.md
│   └── plan-reviewer/SKILL.md
├── scripts/
│   ├── nodes.py                     # Node recording
│   ├── complex-task-monitor.py     # Heartbeat check
│   ├── weekly-violation-report.py  # Weekly report
│   └── deploy.py                  # One-click deploy
├── tasks/
│   ├── active-tasks.jsonl
│   ├── violations.jsonl
│   └── {task_id}/
│       └── nodes.jsonl
└── PROJECTS/superpowers-port/
    └── PROPOSAL.md
```

---

## Quick Start

### 一键部署（自动完成以下所有）

```bash
python3 ~/.openclaw/workspace/skills/superpowers-workflow/scripts/deploy.py
```

**deploy.py 自动完成：**
- ✅ 4个核心 Skill 文件部署
- ✅ 3个脚本部署（nodes.py / monitor / weekly-report）
- ✅ OpenClaw Hook 部署（启动时注入任务状态）
- ✅ SOUL.md 规则自动追加
- ✅ 任务追踪目录初始化
- ✅ PROPOSAL.md + architecture.md 等文档部署

**部署后需手动添加 Cron 任务（OpenClaw API 限制，shell脚本无法自动完成）：**

```bash
# Cron 1: 复杂任务合规检查（每2小时）
openclaw cron add \
  --name "complex-task-monitor" \
  --every "2h" \
  --session isolated \
  --message "执行复杂任务合规检查：python3 ~/.openclaw/workspace/scripts/complex-task-monitor.py"

# Cron 2: 违规周报生成（每周日 20:00）
openclaw cron add \
  --name "违规周报生成" \
  --cron "0 20 * * 0" \
  --tz "Asia/Shanghai" \
  --session isolated \
  --message "执行违规周报生成：python3 ~/.openclaw/workspace/scripts/weekly-violation-report.py"
```

### 重启 Gateway 使 Hook 生效

```bash
openclaw gateway restart
```

### 一键验证部署状态

```bash
# 1. 检查 Hook 是否正常
openclaw hooks list | grep superpowers

# 2. 检查 Cron 任务
openclaw cron list | grep -E "complex-task-monitor|违规周报"

# 3. 检查 Skill 文件
ls ~/.openclaw/workspace/skills/task-classifier/ ~/.openclaw/workspace/skills/complex-task-research/

# 4. 测试节点记录
python3 ~/.openclaw/workspace/scripts/nodes.py node test-001 research_start '{"type":"complex"}'

# 5. 测试合规检查
python3 ~/.openclaw/workspace/scripts/complex-task-monitor.py
```

---

## Testing

After deployment, verify:

```bash
# Test 1: Check skills exist
ls ~/.openclaw/workspace/skills/task-classifier/

# Test 2: Check cron jobs
openclaw cron list

# Test 3: Run node recording test
python3 ~/.openclaw/workspace/scripts/nodes.py node test-001 research_start '{"type":"complex"}'

# Test 4: Run compliance check
python3 ~/.openclaw/workspace/scripts/complex-task-monitor.py
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Skill not triggering | Check SOUL.md has task rules section |
| Nodes not recording | Check nodes.py runs without errors |
| Cron not working | Check openclaw daemon is running |
| Violations not detected | Run complex-task-monitor.py manually |

See `references/troubleshooting.md` for detailed solutions.
