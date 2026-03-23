#!/usr/bin/env python3
"""违规周报生成 — 每周自动运行，分析违规模式，生成改进建议"""

import json
import os
from datetime import datetime, timezone, timedelta
from collections import defaultdict, Counter

TASKS_DIR = os.path.expanduser("~/.openclaw/workspace/tasks")
VIOLATIONS_FILE = os.path.join(TASKS_DIR, "violations.jsonl")
WEEKLY_DIR = os.path.join(TASKS_DIR, "weekly-reports")

def get_violations_last_week():
    """读取过去7天的违规记录"""
    if not os.path.exists(VIOLATIONS_FILE):
        return []
    
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    violations = []
    
    with open(VIOLATIONS_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                ts = datetime.fromisoformat(record['timestamp'].replace('Z', '+00:00'))
                if ts >= cutoff:
                    violations.append(record)
            except:
                continue
    
    return violations

def analyze_patterns(violations):
    """分析违规模式"""
    if not violations:
        return {
            "total": 0,
            "by_type": {},
            "by_task": {},
            "high_frequency": [],
            "insights": []
        }
    
    # 按违规类型统计
    type_counter = Counter()
    task_counter = Counter()
    phase_counter = Counter()
    
    for v in violations:
        type_counter[v.get('violation', 'unknown')] += 1
        task_counter[v.get('task_id', 'unknown')] += 1
        phase_counter[v.get('phase', 'unknown')] += 1
    
    # 高频违规（≥1次，Human Gate 类违规即使1次也需关注）
    critical_patterns = ['design_approved', 'plan_approved', 'phase order']
    high_freq = []
    for v, c in type_counter.items():
        if c >= 2:
            high_freq.append((v, c))
        elif any(p in v.lower() for p in critical_patterns):
            high_freq.append((v, c))  # Human Gate 类违规，1次也列入
    high_freq.sort(key=lambda x: -x[1])  # 按频率降序排列    
    # 生成洞察
    insights = []
    
    if not violations:
        insights.append("上周无违规记录，流程运行良好。")
    else:
        # 找出最常见的问题
        if high_freq:
            top_violation, count = high_freq[0]
            insights.append(f"最频繁的违规类型：'{top_violation}'（出现 {count} 次），建议优先修复。")
        
        # 分析 phase 分布
        if phase_counter:
            top_phase = phase_counter.most_common(1)[0]
            insights.append(f"违规主要集中在 phase '{top_phase[0]}'，该节点是流程薄弱点。")
        
        # 同比上周
        insights.append(f"本周共记录 {len(violations)} 条违规，涉及 {len(task_counter)} 个任务。")
    
    return {
        "total": len(violations),
        "by_type": dict(type_counter),
        "by_task": dict(task_counter),
        "by_phase": dict(phase_counter),
        "high_frequency": high_freq,
        "insights": insights
    }

def generate_recommendations(analysis):
    """基于分析生成改进建议"""
    recommendations = []
    
    if analysis['total'] == 0:
        recommendations.append({
            "priority": "info",
            "category": "正向反馈",
            "suggestion": "本周零违规，建议继续保持当前流程执行习惯。"
        })
        return recommendations
    
    # 高频违规 → 建议更新 skill 或流程
    for violation, count in analysis['high_frequency'][:3]:
        if 'design_approved' in violation or 'plan_approved' in violation:
            recommendations.append({
                "priority": "high",
                "category": "Human Gate 节点",
                "suggestion": f"'{violation}' 出现 {count} 次。建议：在 complex-task-research skill 中强化 HARD-GATE 节点写入规则，确保用户确认时立即调用节点写入命令。",
                "action": "修改 skill 流程，在每个 Human Gate 确认后增加节点写入步骤。"
            })
        elif 'subtask' in violation:
            recommendations.append({
                "priority": "medium",
                "category": "Review 流程",
                "suggestion": f"'{violation}' 出现 {count} 次。建议：检查 plan.md 中子任务描述是否足够精确，减少理解偏差。",
                "action": "在 plan-reviewer skill 中增加子任务描述清晰度检查。"
            })
        elif 'phase order' in violation.lower():
            recommendations.append({
                "priority": "high",
                "category": "流程顺序",
                "suggestion": "Phase 顺序违规，说明执行顺序被跳过。建议在 SOUL.md 中强调禁止跳过任何 phase。",
                "action": "在 complex-task-research skill 开头增加警告。"
            })
        else:
            recommendations.append({
                "priority": "low",
                "category": "其他",
                "suggestion": f"'{violation}' 出现 {count} 次，需要人工审查具体原因。",
                "action": "查看 violations.jsonl 中对应任务的具体记录。"
            })
    
    return recommendations

def generate_report():
    """生成完整周报"""
    violations = get_violations_last_week()
    analysis = analyze_patterns(violations)
    recommendations = generate_recommendations(analysis)
    
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    report_date = now.strftime("%Y-%m-%d")
    
    # Markdown 报告
    report = f"""# 违规周报

> 报告周期：{week_ago.strftime('%Y-%m-%d')} ~ {now.strftime('%Y-%m-%d')}
> 生成时间：{now.strftime('%Y-%m-%d %H:%M UTC')}

---

## 执行摘要

| 指标 | 数值 |
|------|------|
| 违规总数 | {analysis['total']} |
| 涉及任务数 | {len(analysis['by_task'])} |
| 高频违规类型数 | {len(analysis['high_frequency'])} |

---

## 洞察

"""
    for insight in analysis['insights']:
        report += f"- {insight}\n"
    
    report += "\n## 违规类型分布\n\n"
    if analysis['by_type']:
        for vtype, count in sorted(analysis['by_type'].items(), key=lambda x: -x[1]):
            report += f"- {vtype}：{count} 次\n"
    else:
        report += "_无违规记录_\n"
    
    report += "\n## 改进建议\n\n"
    if recommendations:
        for i, rec in enumerate(recommendations, 1):
            priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢", "info": "ℹ️"}.get(rec['priority'], "•")
            report += f"""### {priority_emoji} {rec['priority'].upper()}: {rec['category']}

**问题：** {rec['suggestion']}

**建议行动：** {rec.get('action', '需人工判断')}

---
"""
    else:
        report += "_无改进建议_\n"
    
    report += f"""

## 附录：本周违规明细

| 时间 | 任务ID | Phase | 违规描述 |
|------|--------|-------|---------|
"""
    for v in sorted(violations, key=lambda x: x.get('timestamp', '')):
        task_short = v.get('task_id', 'unknown')[:8]
        report += f"| {v.get('timestamp', '')} | {task_short}... | {v.get('phase', '')} | {v.get('violation', '')} |\n"
    
    report += f"""

---
*本报告由 complex-task-monitor 周报脚本自动生成*
"""
    
    return report, analysis, recommendations

def main():
    os.makedirs(WEEKLY_DIR, exist_ok=True)
    
    report, analysis, recommendations = generate_report()
    
    # 保存报告
    now = datetime.now(timezone.utc)
    filename = f"weekly-violation-report-{now.strftime('%Y-%m-%d')}.md"
    filepath = os.path.join(WEEKLY_DIR, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✅ 周报已生成：{filepath}")
    print(f"\n本周违规总数：{analysis['total']}")
    print(f"高频违规类型：{len(analysis['high_frequency'])}")
    print(f"改进建议数：{len(recommendations)}")
    
    if analysis['high_frequency']:
        print("\n⚠️  高频违规 TOP 3：")
        for violation, count in analysis['high_frequency'][:3]:
            print(f"  - [{count}x] {violation}")

if __name__ == "__main__":
    main()
