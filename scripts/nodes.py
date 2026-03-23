#!/usr/bin/env python3
"""节点记录写入工具 - 复杂任务流程节点记录"""

import json
import sys
import os
import re
import fcntl
from datetime import datetime, timezone

TASKS_DIR = os.path.expanduser("~/.openclaw/workspace/tasks")

# 合法的 phase 名称集合（用于验证）
VALID_PHASES = {
    # Simple task phases
    'start', 'done', 'self_check', 'delivered',
    # Complex task phases
    'research_start', 'research_done',
    'design_proposed', 'design_approved',
    'plan_generated', 'plan_reviewed', 'plan_approved',
    'subtask_dispatched', 'subtask_spec_review',
    'subtask_quality_review', 'subtask_done',
    'all_subtasks_done', 'delivered',
}

# Task ID 必须符合 UUID 格式，防止路径遍历
TASK_ID_PATTERN = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.IGNORECASE)


def validate_task_id(task_id):
    """验证 task_id 格式，防止路径遍历攻击"""
    if not TASK_ID_PATTERN.match(task_id):
        raise ValueError(f"Invalid task_id format: '{task_id}'. Must be a UUID.")


def validate_phase(phase):
    """验证 phase 名称"""
    if phase not in VALID_PHASES:
        raise ValueError(f"Invalid phase: '{phase}'. Must be one of: {', '.join(sorted(VALID_PHASES))}")


def _write_jsonl(filepath, records, mode='a'):
    """原子化写入 JSONL：先写临时文件，再 rename（利用文件系统原子性）"""
    tmp = filepath + f".{os.getpid()}.tmp"
    with open(tmp, 'w', encoding='utf-8') as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.rename(tmp, filepath)  # atomic on POSIX


def _append_jsonl(filepath, record):
    """追加单条记录到 JSONL，使用文件锁防止并发冲突"""
    with open(filepath, 'a', encoding='utf-8') as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def write_node(task_id, node_type, phase, subtask_id=None, **extra):
    """写入一条节点记录到 JSONL"""
    validate_task_id(task_id)
    validate_phase(phase)

    record = {
        "task_id": task_id,
        "type": node_type,
        "phase": phase,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    if subtask_id:
        record["subtask_id"] = subtask_id
    record.update(extra)

    # 按 task_id 写入独立文件（complex 和 simple 统一存到各自任务目录）
    task_dir = os.path.join(TASKS_DIR, task_id)
    os.makedirs(task_dir, exist_ok=True)
    filepath = os.path.join(task_dir, "nodes.jsonl")

    _append_jsonl(filepath, record)

    print(f"✓ 节点写入 [{phase}]: {filepath}")


def update_active_task(task_id, topic, status, current_phase):
    """更新进行中任务状态"""
    validate_task_id(task_id)

    record = {
        "task_id": task_id,
        "topic": topic,
        "status": status,
        "current_phase": current_phase,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    filepath = os.path.join(TASKS_DIR, "active-tasks.jsonl")

    # 读取现有记录，过滤掉同一 task_id 的旧记录
    records = []
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        if r.get("task_id") != task_id:
                            records.append(r)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    # 添加新记录
    records.append(record)

    # 全量重写（需要锁）
    _write_jsonl(filepath, records, mode='w')

    print(f"✓ 任务状态更新 [{task_id}]: {status} @ {current_phase}")


def write_violation(task_id, phase, violation_desc):
    """写入违规记录"""
    validate_task_id(task_id)

    record = {
        "task_id": task_id,
        "phase": phase,
        "violation": violation_desc,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    filepath = os.path.join(TASKS_DIR, "violations.jsonl")

    _append_jsonl(filepath, record)

    print(f"⚠ 违规记录 [{task_id}@{phase}]: {violation_desc}")


def create_task_dir(task_id):
    """为每个任务创建独立目录"""
    validate_task_id(task_id)
    task_dir = os.path.join(TASKS_DIR, task_id)
    os.makedirs(task_dir, exist_ok=True)
    return task_dir


def check_node(task_id, phase):
    """检查某任务的某节点是否已存在，返回节点记录或None"""
    validate_task_id(task_id)
    filepath = os.path.join(TASKS_DIR, task_id, "nodes.jsonl")
    if not os.path.exists(filepath):
        return None
    with open(filepath, "r", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_SH)
        try:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    if r.get("task_id") == task_id and r.get("phase") == phase:
                        return r
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    return None


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("用法: nodes.py <node|active|violation|check> <task_id> <phase> [extra_json]")
        sys.exit(1)

    cmd = sys.argv[1]
    task_id = sys.argv[2]
    phase = sys.argv[3]
    extra = {}

    if len(sys.argv) > 4 and sys.argv[4].strip():
        try:
            extra = json.loads(sys.argv[4])
        except json.JSONDecodeError:
            extra = {}

    try:
        if cmd == "node":
            node_type = extra.pop("type", "complex")
            subtask_id = extra.pop("subtask_id", None)
            write_node(task_id, node_type, phase, subtask_id, **extra)
        elif cmd == "active":
            topic = extra.get("topic", "")
            status = extra.get("status", "active")
            update_active_task(task_id, topic, status, phase)
        elif cmd == "violation":
            violation_desc = extra.get("violation", "")
            write_violation(task_id, phase, violation_desc)
        elif cmd == "check":
            result = check_node(task_id, phase)
            if result:
                print(f"EXISTS:{json.dumps(result)}")
                sys.exit(0)
            else:
                print(f"NOT_FOUND")
                sys.exit(1)
        else:
            print(f"未知命令: {cmd}")
            sys.exit(1)
    except ValueError as e:
        print(f"错误: {e}")
        sys.exit(1)
