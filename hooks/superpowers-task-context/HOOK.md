---
name: superpowers-task-context
description: "在 agent:bootstrap 时注入进行中任务状态，提醒模型当前是否有未完成的复杂任务"
homepage: https://docs.openclaw.ai/automation/hooks
metadata:
  openclaw:
    emoji: "📋"
    events: ["agent:bootstrap"]
---

# Superpowers Task Context Hook

## 功能

在每次 agent 启动（bootstrap）时，自动读取 `~/.openclaw/workspace/tasks/active-tasks.jsonl`，将进行中的复杂任务状态注入到上下文中，提醒模型当前任务的进度和待处理节点。

## 触发时机

- `agent:bootstrap` — 当 agent 启动、workspace bootstrap 文件加载之前

## 行为

1. 读取 `~/.openclaw/workspace/tasks/active-tasks.jsonl`
2. 查找所有 `status: active` 的任务
3. 对于每个进行中任务，注入任务状态提醒
4. 如果有任务缺少必要的 Gate 节点（design_approved / plan_approved），发出警告

## 输出示例

注入到上下文的提醒：

```
📋 进行中的复杂任务：
- 任务ID: 550e8400-... | 主题: 美股2025年初暴跌调研
  当前阶段: Phase 4 (执行中)
  状态: active
  下一节点: 等待 sub-003, sub-004 完成 → 两阶段 review

⚠️ 提醒：
- 此任务处于 Phase 4，请确保每个子任务完成后执行两阶段 review
- 请在每次 phase 完成后调用 nodes.py 记录节点
```

## 依赖

- Node.js
- Python 3 (用于读取 JSONL 文件)

## 配置

无需配置，读取固定路径 `~/.openclaw/workspace/tasks/active-tasks.jsonl`

## Subagent 会话过滤

当前通过 `sessionKey.includes(':subagent:')` 判断是否为 subagent 会话，并跳过注入。
**已知限制**：此判断逻辑依赖 OpenClaw session key 格式约定。如果 OpenClaw 版本更新导致 subagent session key 格式变化，此判断会失效。验证方法：在 subagent session 中检查 `event.sessionKey` 的实际格式。
