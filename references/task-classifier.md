---
name: task-classifier
description: "Use when any user task is received — determines whether it is simple (≤5min, single module) or complex (multi-module, multi-scenario, or requires research)"
---

# 任务分类

## 复杂度判定

**走简单流，如果全部满足：**
- 能在 5 分钟内完成
- 单个模块，无多系统联动
- 不需要调研/查资料/跨来源汇总

**走复杂流，如果满足任一：**
- 需要多模块/多系统联动
- 需要调研（查市场、分析、对比）
- 包含 2+ 独立子任务
- 输出需要多来源汇总

**不确定时：** 默认走复杂流（保守策略）

## 输出

完成判定后，明确告知用户：
- 简单任务 → "这是简单任务，直接执行"
- 复杂任务 → "这是复杂任务，需要：调研 → 设计 → 计划 → 执行"

## 触发后续 Skill

- 简单任务 → 调用 `simple-task-execution` skill
- 复杂任务 → 调用 `complex-task-research` skill
