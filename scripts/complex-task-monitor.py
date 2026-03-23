#!/usr/bin/env python3
"""复杂任务合规检查 - Heartbeat 检查脚本

每 2 小时运行一次，检查：
1. 进行中任务是否按 phase 顺序推进
2. Human Gate 确认记录是否存在
3. 每个子任务是否完成两阶段 review
4. 是否有违规情况

输出：检查结果 + 违规写入 violations.jsonl
"""

import json
import os
import re
from datetime import datetime, timedelta, timezone
from collections import defaultdict

TASKS_DIR = os.path.expanduser("~/.openclaw/workspace/tasks")
VIOLATIONS_FILE = os.path.join(TASKS_DIR, "violations.jsonl")
ACTIVE_FILE = os.path.join(TASKS_DIR, "active-tasks.jsonl")

# 合规 phase 顺序
# 必须与 complex-task-research.md 和 simple-task-execution.md 严格对齐
VALID_PHASE_ORDER = [
    'research_start',      # 0
    'research_done',      # 1
    'design_proposed',     # 2
    'design_approved',     # 3
    'plan_generated',     # 4
    'plan_reviewed',      # 5
    'plan_approved',      # 6
    'subtask_dispatched', # 7 (循环：子任务分派)
    'subtask_spec_review', # 8
    'subtask_quality_review', # 9
    'subtask_done',       # 10
    'all_subtasks_done',  # 11
    'delivered'           # 12
]

# Human Gate 检查：gate phase 出现时，前置 phase 必须已存在
HUMAN_GATE_PHASES = {
    'design_approved': 'design_proposed',
    'plan_approved': ['plan_generated', 'plan_reviewed']
}

def get_phase_index(phase):
    """获取 phase 在顺序中的索引"""
    if phase.startswith('subtask_'):
        return 7  # subtask_* phases 在索引 7（subtask_dispatched）
    return VALID_PHASE_ORDER.index(phase) if phase in VALID_PHASE_ORDER else -1

def check_phase_order(nodes):
    """检查 phase 顺序是否合规"""
    phases = [n['phase'] for n in nodes]
    for i in range(1, len(phases)):
        prev_idx = get_phase_index(phases[i-1])
        curr_idx = get_phase_index(phases[i])
        if curr_idx < prev_idx:
            return False, f"Phase 顺序违规: {phases[i-1]} -> {phases[i]}"
    return True, "OK"

def check_human_gates(nodes):
    """检查 Human Gate 确认记录

    两条规则：
    1. gate 出现时，前置 phase 必须已存在于 phases 集合中
    2. 前置 phase 必须出现在 gate 之前（索引小于 gate），禁止在 gate 之后重复出现
    """
    phases = [n['phase'] for n in nodes]
    phase_set = set(phases)
    violations = []

    for gate_phase, required_list in HUMAN_GATE_PHASES.items():
        if gate_phase not in phase_set:
            continue  # gate 未出现，跳过

        gate_idx = phases.index(gate_phase)
        required = required_list if isinstance(required_list, list) else [required_list]

        for req in required:
            if req not in phase_set:
                violations.append(f"HUMAN_GATE 违规: {gate_phase} 缺少前置 {req}")
            elif phases.index(req) > gate_idx:
                violations.append(f"HUMAN_GATE 违规: {gate_phase} 的前置 {req} 出现在了 gate 之后")

    return violations

def check_subtask_reviews(nodes):
    """检查子任务是否完成两阶段 review"""
    violations = []
    subtask_nodes = defaultdict(list)
    
    for n in nodes:
        if n.get('subtask_id'):
            subtask_nodes[n['subtask_id']].append(n)
    
    for sub_id, sub_nodes in subtask_nodes.items():
        phases = {n['phase'] for n in sub_nodes}
        required = {'subtask_dispatched', 'subtask_spec_review', 'subtask_quality_review', 'subtask_done'}
        missing = required - phases
        if missing:
            violations.append(f"Subtask {sub_id[:8]}... 缺少: {', '.join(missing)}")
        
        # 检查打回次数
        spec_fails = [n for n in sub_nodes if n['phase'] == 'subtask_spec_review' and n.get('result') == 'fail']
        quality_fails = [n for n in sub_nodes if n['phase'] == 'subtask_quality_review' and n.get('result') == 'fail']
        if len(spec_fails) > 2:
            violations.append(f"Subtask {sub_id[:8]}... spec_review 打回超过2次")
        if len(quality_fails) > 2:
            violations.append(f"Subtask {sub_id[:8]}... quality_review 打回超过2次")
    
    return violations

def run_check():
    """执行检查"""
    results = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": [],
        "violations_found": 0
    }
    
    # 读取所有任务目录下的 nodes.jsonl（只处理 UUID 格式的目录名）
    UUID_DIR_PATTERN = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.IGNORECASE)
    node_files = []
    for entry in os.listdir(TASKS_DIR):
        if not UUID_DIR_PATTERN.match(entry):
            continue  # 跳过非 UUID 目录名（如 "weekly-reports"）
        task_dir = os.path.join(TASKS_DIR, entry)
        if os.path.isdir(task_dir):
            nodes_file = os.path.join(task_dir, 'nodes.jsonl')
            if os.path.exists(nodes_file):
                node_files.append((entry, nodes_file))
    
    for task_id, filepath in node_files:
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                nodes = [json.loads(line) for line in f if line.strip()]
        except Exception as e:
            results["checks"].append({
                "task_id": task_id,
                "status": "error",
                "message": str(e)
            })
            continue
        
        if not nodes:
            continue
        
        task_violations = []
        
        # 1. Phase 顺序检查
        ok, msg = check_phase_order(nodes)
        if not ok:
            task_violations.append(msg)
        
        # 2. Human Gate 检查
        gate_violations = check_human_gates(nodes)
        task_violations.extend(gate_violations)
        
        # 3. 子任务 Review 检查
        review_violations = check_subtask_reviews(nodes)
        task_violations.extend(review_violations)
        
        # 写入违规
        for v in task_violations:
            violation_record = {
                "task_id": task_id,
                "violation": v,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "check_type": "heartbeat"
            }
            with open(VIOLATIONS_FILE, 'a', encoding='utf-8') as f:
                f.write(json.dumps(violation_record, ensure_ascii=False) + "\n")
            results["violations_found"] += 1
        
        results["checks"].append({
            "task_id": task_id,
            "status": "violations" if task_violations else "ok",
            "violation_count": len(task_violations),
            "violations": task_violations
        })
    
    return results

def print_report(results):
    """打印检查报告"""
    print(f"\n{'='*50}")
    print(f"复杂任务合规检查")
    print(f"{'='*50}")
    print(f"检查时间: {results['timestamp']}")
    print(f"检查任务数: {len(results['checks'])}")
    print(f"违规数量: {results['violations_found']}")
    print()
    
    for check in results['checks']:
        task_short = check['task_id'][:8]
        if check['status'] == 'ok':
            print(f"  ✅ {task_short}... OK")
        elif check['status'] == 'violations':
            print(f"  ⚠️  {task_short}... {check['violation_count']} 个违规:")
            for v in check['violations']:
                print(f"     - {v}")
        else:
            print(f"  ❌ {task_short}... {check['message']}")
    
    if results['violations_found'] > 0:
        print(f"\n⚠️  违规已写入: {VIOLATIONS_FILE}")
    else:
        print(f"\n✅ 所有检查通过")

if __name__ == "__main__":
    results = run_check()
    print_report(results)
