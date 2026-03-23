---
name: simple-task-execution
description: "Use when task-classifier marks a task as simple"
---

# 简单任务执行

## 触发条件

task-classifier 已明确判定为简单任务（≤5分钟，单模块）

## 任务 ID

每个任务生成唯一 task_id：`uuidgen`，格式：`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

## 流程

**1. 执行任务**
- 直接执行，不额外调研
- 不需要生成设计方案

**2. 自检输出**
- 对照用户原始需求逐条核对
- 检查：覆盖完整？无明显错误？可直接使用？
- 如有问题 → 重新执行（最多2次）

**3. 交付用户**
- 输出结果

**4. 节点记录**
- 每任务写入 4 条记录到 `~/.openclaw/workspace/tasks/{task_id}/nodes.jsonl`
- 使用 `nodes.py` 写入：`python3 ~/.openclaw/workspace/scripts/nodes.py node <task_id> <phase> '{"type":"simple"}'`

## 节点记录格式

```jsonl
{"task_id": "uuid", "type": "simple", "phase": "start", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "done", "output_summary": "...", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "self_check", "result": "pass|fail", "timestamp": "ISO8601"}
{"task_id": "uuid", "type": "simple", "phase": "delivered", "timestamp": "ISO8601"}
```

## 异常处理

如执行被用户打回，写入 `~/.openclaw/workspace/.learnings/simple-task-issues.md`：
- 打回时间、原因、第几次打回
- 累计 3 次打回 → 升级为复杂任务处理
