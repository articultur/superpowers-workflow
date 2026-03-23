# Superpowers Workflow — Architecture

## Overall Architecture

```
User Input
    │
    ▼
┌────────────────────────┐
│   task-classifier      │ ← Skill 1: Always triggers first
│   (Complexity Check)    │
└───────────┬────────────┘
            │
    ┌───────┴───────┐
    ▼               ▼
┌─────────┐   ┌─────────────────────┐
│  Simple │   │      Complex        │
│  Task   │   │      Task           │
└────┬────┘   └──────────┬──────────┘
     │                     │
     ▼                     ▼
┌─────────────────┐ ┌─────────────────────────────┐
│ simple-task-    │ │ complex-task-research        │
│ execution       │ │                             │
│ (Skill 2)      │ │ Phase 1: Research           │
│                 │ │ Phase 2: Design → [HGate]  │
│ Execute →       │ │ Phase 3: Plan → [HGate]     │
│ Self-check →    │ │ Phase 4: Execute (subagent)  │
│ Deliver →       │ │   └→ Two-stage review      │
│ Node record     │ │ Phase 5: Aggregate →        │
└─────────────────┘ │   Deliver                    │
                    └─────────────────────────────┘

ENFORCEMENT LAYER (Background)
┌─────────────────────────────────────────────────────┐
│  SOUL.md Rules        → Behavioral constraints       │
│  Heartbeat Monitor     → Every 2h compliance check   │
│  violations.jsonl     → Real-time violation log     │
│  Weekly Report        → Pattern analysis + fix      │
└─────────────────────────────────────────────────────┘
```

## Simple Task Flow

```
Task Received
    │
    ▼
┌─────────────────────┐
│ task-classifier     │ → Simple? Yes
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ simple-task-        │
│ execution           │
│                     │
│ 1. Execute          │
│ 2. Self-check       │ ← Pass? No → Re-execute (≤2x)
│ 3. Deliver          │
│ 4. Record nodes     │   (4 nodes)
└─────────────────────┘
```

## Complex Task Flow

```
Task Received
    │
    ▼
┌─────────────────────┐
│ task-classifier     │ → Complex? Yes
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────────────────────────────────┐
│ PHASE 1: Research                                   │
│ - Check context files, docs                          │
│ - Web search / data gathering                        │
│ - Output: Research summary                          │
│ Nodes: research_start → research_done                │
└─────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────┐
│ PHASE 2: Design → [HUMAN GATE]                      │
│ - Propose 2-3 options with tradeoffs                │
│ - Present in sections, get approval per section    │
│ - Save design doc                                   │
│ Nodes: design_proposed → [design_approved*]        │
│ * Must write immediately when user approves         │
└─────────────────────────────────────────────────────┘
           │ User approves
           ▼
┌─────────────────────────────────────────────────────┐
│ PHASE 3: Plan → [HUMAN GATE]                        │
│ - Break into 2-5 min micro-tasks                   │
│ - Label dependencies (parallel vs serial)           │
│ - Review with plan-reviewer                         │
│ - Present to user for approval                     │
│ Nodes: plan_generated → plan_reviewed → [plan_approved*]
└─────────────────────────────────────────────────────┘
           │ User approves
           ▼
┌─────────────────────────────────────────────────────┐
│ PHASE 4: Execute (Subagent Dispatch)                │
│                                                     │
│ Task Dependency Graph:                               │
│   Task1 ──→ Task2 ──→ Task3                        │
│       └──→ Task4 (parallel, max 10)               │
│                                                     │
│ Per Task:                                           │
│   Dispatch → Stage1 Review → Stage2 Review        │
│           ↓ Fail?     ↓ Fail?                       │
│         Reject (≤2x)  Reject (≤2x)                 │
│                                                     │
│ Nodes per subtask:                                  │
│   subtask_dispatched → subtask_spec_review →       │
│   subtask_quality_review → subtask_done           │
└─────────────────────────────────────────────────────┘
           │ All done
           ▼
┌─────────────────────────────────────────────────────┐
│ PHASE 5: Aggregate & Deliver                        │
│ - Combine all subtask outputs                       │
│ - Self-check against design + requirements         │
│ - Deliver to user                                  │
│ Nodes: all_subtasks_done → delivered               │
└─────────────────────────────────────────────────────┘
```

## Constraint Layer Stack

```
┌──────────────────────────────────────────────────────────────┐
│ LAYER 0: OpenClaw Hook (Bootstrap Reminder)                 │
│ superpowers-task-context: Injects active task status         │
│ on every agent:bootstrap event                              │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│ LAYER 1: SOUL.md (Top — Identity & Behavior)                │
│ "Must classify task first" / "No execution without approval" │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│ LAYER 2: Skills + HARD-GATE (Workflow Triggers)             │
│ task-classifier → simple-task-execution / complex-task-research │
│ <HARD-GATE> blocks embedded in skills                      │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│ LAYER 3: Node Recording (Process Trace)                      │
│ Each phase must write to nodes.jsonl                         │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│ LAYER 4: Heartbeat Monitor (Background Guardian)             │
│ Every 2h: Check phase order, gate records, review completion  │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│ LAYER 5: Weekly Report + Self-Improvement (Learning Loop)    │
│ Pattern analysis → Skill updates → Violation prevention     │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│ LAYER 6: Human Gates (Manual Verification)                   │
│ Phase 2 & 3 require explicit user approval                  │
└──────────────────────────────────────────────────────────────┘
```

## Node Recording Schema

### Simple Task (4 nodes)
```jsonl
{"task_id": "uuid", "type": "simple", "phase": "start", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "done", "output_summary": "...", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "self_check", "result": "pass|fail", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "delivered", "timestamp": "ISO8601"}
```

### Complex Task (13+ nodes)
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

## File Storage Structure

```
~/.openclaw/workspace/
├── skills/
│   ├── task-classifier/SKILL.md
│   ├── simple-task-execution/SKILL.md
│   ├── complex-task-research/SKILL.md
│   ├── plan-reviewer/SKILL.md
│   └── superpowers-workflow/SKILL.md
├── scripts/
│   ├── nodes.py                     # Node recording utility
│   ├── complex-task-monitor.py       # Heartbeat check
│   └── weekly-violation-report.py   # Weekly analysis
├── tasks/
│   ├── active-tasks.jsonl            # Active task status
│   ├── violations.jsonl             # Violation records
│   ├── weekly-reports/              # Weekly reports
│   │   └── weekly-violation-report-YYYY-MM-DD.md
│   └── {task_id}/
│       ├── nodes.jsonl               # Per-task node records
│       ├── design.md
│       ├── plan.md
│       └── report.md
└── PROJECTS/superpowers-port/
    └── PROPOSAL.md
```
