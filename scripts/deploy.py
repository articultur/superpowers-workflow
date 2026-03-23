#!/usr/bin/env python3
"""
Superpowers Workflow — Automated Deployment Script

Deploys the complete Superpowers workflow system to an OpenClaw instance.
Run this once on a new OpenClaw to enable the workflow.

Usage:
    python3 deploy.py
"""

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone

# Configuration
WORKSPACE = os.path.expanduser("~/.openclaw/workspace")
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
TASKS_DIR = os.path.join(WORKSPACE, "tasks")
SCRIPTS_DIR = os.path.join(WORKSPACE, "scripts")
PROJECTS_DIR = os.path.join(WORKSPACE, "PROJECTS", "superpowers-port")

SKILL_FILES = {
    "task-classifier": os.path.join(SKILLS_DIR, "task-classifier", "SKILL.md"),
    "simple-task-execution": os.path.join(SKILLS_DIR, "simple-task-execution", "SKILL.md"),
    "complex-task-research": os.path.join(SKILLS_DIR, "complex-task-research", "SKILL.md"),
    "plan-reviewer": os.path.join(SKILLS_DIR, "plan-reviewer", "SKILL.md"),
}

SCRIPT_FILES = {
    "nodes.py": os.path.join(SCRIPTS_DIR, "nodes.py"),
    "complex-task-monitor.py": os.path.join(SCRIPTS_DIR, "complex-task-monitor.py"),
    "weekly-violation-report.py": os.path.join(SCRIPTS_DIR, "weekly-violation-report.py"),
}

SOUL_FILE = os.path.join(WORKSPACE, "SOUL.md")

DEPLOY_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    END = "\033[0m"


def log(msg, color=Colors.BLUE):
    print(f"{color}{msg}{Colors.END}")


def step(num, desc):
    log(f"\n{'='*50}", Colors.BLUE)
    log(f"Step {num}: {desc}", Colors.GREEN)
    log(f"{'='*50}", Colors.BLUE)


def error(msg):
    log(f"ERROR: {msg}", Colors.RED)
    return False


def success(msg):
    log(f"✓ {msg}", Colors.GREEN)


def warning(msg):
    log(f"⚠ {msg}", Colors.YELLOW)


def run_cmd(cmd, capture=True):
    """Run shell command, return output."""
    if isinstance(cmd, str):
        cmd = cmd.split()
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 and capture:
        warning(f"Command failed: {' '.join(cmd)}")
        warning(f"stderr: {result.stderr.strip()}")
    return result


def check_prerequisites():
    """Check if running on a valid OpenClaw instance."""
    step(0, "Checking prerequisites")
    
    if not os.path.exists(WORKSPACE):
        return error(f"Workspace not found: {WORKSPACE}")
    
    success(f"Workspace found: {WORKSPACE}")
    return True


def cleanup():
    """Clean up old pycache and temporary files before deployment."""
    step(0.5, "Cleaning up temp files")
    
    dirs_to_clean = [
        os.path.join(SCRIPTS_DIR, "__pycache__"),
        os.path.join(SKILLS_DIR, "task-classifier", "__pycache__"),
        os.path.join(SKILLS_DIR, "simple-task-execution", "__pycache__"),
        os.path.join(SKILLS_DIR, "complex-task-research", "__pycache__"),
        os.path.join(SKILLS_DIR, "plan-reviewer", "__pycache__"),
    ]
    
    for d in dirs_to_clean:
        if os.path.exists(d):
            shutil.rmtree(d)
            success(f"Cleaned: {d}")
        else:
            pass  # skip non-existent
    
    success("Cleanup done")
    return True


def create_directories():
    """Create all required directories."""
    step(1, "Creating directory structure")
    
    dirs_to_create = [
        SKILLS_DIR,
        os.path.join(SKILLS_DIR, "task-classifier"),
        os.path.join(SKILLS_DIR, "simple-task-execution"),
        os.path.join(SKILLS_DIR, "complex-task-research"),
        os.path.join(SKILLS_DIR, "plan-reviewer"),
        TASKS_DIR,
        SCRIPTS_DIR,
        os.path.join(TASKS_DIR, "weekly-reports"),
        PROJECTS_DIR,
    ]
    
    for d in dirs_to_create:
        os.makedirs(d, exist_ok=True)
        success(f"Created: {d}")
    
    return True


def deploy_skills():
    """Deploy all skill files."""
    step(2, "Deploying skill files")
    
    source_skill_dir = DEPLOY_SKILL_DIR
    
    for skill_name, dest_path in SKILL_FILES.items():
        source_path = os.path.join(source_skill_dir, "references", f"{skill_name}.md")
        
        if os.path.exists(source_path):
            shutil.copy2(source_path, dest_path)
            success(f"Deployed: {skill_name}")
        else:
            # Check if skill already exists in workspace
            if os.path.exists(dest_path):
                success(f"Already exists (skip): {skill_name}")
            else:
                return error(f"Source not found: {source_path}")
    
    return True


def deploy_scripts():
    """Deploy all script files."""
    step(3, "Deploying script files")
    
    source_scripts_dir = os.path.join(DEPLOY_SKILL_DIR, "scripts")
    
    for script_name, dest_path in SCRIPT_FILES.items():
        source_path = os.path.join(source_scripts_dir, script_name)
        
        if os.path.exists(source_path):
            shutil.copy2(source_path, dest_path)
            os.chmod(dest_path, 0o755)
            success(f"Deployed: {script_name}")
        else:
            if os.path.exists(dest_path):
                success(f"Already exists (skip): {script_name}")
            else:
                return error(f"Source not found: {source_path}")
    
    return True


def deploy_hooks():
    """Deploy Superpowers task context hook."""
    step(3.5, "Deploying OpenClaw hooks")
    
    HOOK_NAME = "superpowers-task-context"
    HOOKS_DIR = os.path.expanduser("~/.openclaw/hooks")
    dest_hook_dir = os.path.join(HOOKS_DIR, HOOK_NAME)
    
    # Create hook directory
    os.makedirs(dest_hook_dir, exist_ok=True)
    
    # Copy hook files
    source_hook_dir = os.path.join(DEPLOY_SKILL_DIR, "hooks", HOOK_NAME)
    
    hook_files = {
        "HOOK.md": os.path.join(source_hook_dir, "HOOK.md"),
        "handler.js": os.path.join(source_hook_dir, "handler.js"),
    }
    
    for name, source_path in hook_files.items():
        if os.path.exists(source_path):
            shutil.copy2(source_path, os.path.join(dest_hook_dir, name))
            success(f"Deployed hook: {name}")
        else:
            warning(f"Hook source not found: {source_path}")
    
    success(f"Hook '{HOOK_NAME}' deployed to {dest_hook_dir}")
    success("Hook will be auto-loaded by OpenClaw on next gateway restart")
    
    return True


def update_soul_md():
    """Add Superpowers rules to SOUL.md if not already present."""
    step(4, "Updating SOUL.md")
    
    if not os.path.exists(SOUL_FILE):
        return error(f"SOUL.md not found: {SOUL_FILE}")
    
    with open(SOUL_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Check if already updated
    if "任务处理规则（Superpowers 模式）" in content:
        success("SOUL.md already contains Superpowers rules (skip)")
        return True
    
    # Find insertion point (before "会话启动清单")
    marker = "\n## 会话启动清单（非简单任务）"
    
    rules_text = """

## 任务处理规则（Superpowers 模式）

### 任务复杂度判定

**任何任务进入时，必须先判定复杂度：**

- 读取 `~/.openclaw/workspace/skills/task-classifier/SKILL.md` 并按其规则判定
- 简单任务（≤5分钟 + 单模块）→ 调用 `simple-task-execution`
- 复杂任务（多模块/多场景/需调研）→ 调用 `complex-task-research`
- **不确定时默认走复杂流**（保守策略）

### 简单任务规则

- 调用 `simple-task-execution` skill
- 执行后自检，不合格就打回重做（最多2次）
- 交付后必须记录节点（4条到 simple-task-nodes.jsonl）
- 累计 3 次打回 → 升级为复杂任务处理

### 复杂任务强制流程（HARD-GATE）

1. **设计方案未获用户书面确认 → 不执行任何操作**
2. **执行计划未获用户书面确认 → 不调用 subagent**
3. **子任务完成后必须两阶段 review → 才能进入下一子任务**

### Subagent 分派规则

- 无依赖子任务：最多 10 个并行
- 有依赖子任务：必须串行
- 每个 subagent 完成后必须两阶段 review（规格 → 质量）
- 同一子任务最多打回 2 次，第 2 次仍失败 → 标记失败并上报用户

"""
    
    if marker in content:
        new_content = content.replace(marker, rules_text + marker)
        with open(SOUL_FILE, "w", encoding="utf-8") as f:
            f.write(new_content)
        success("Added Superpowers rules to SOUL.md")
        return True
    else:
        error("Could not find insertion point in SOUL.md — Superpowers rules NOT added")
        error("Please manually add the task rules section to SOUL.md")
        return False


def create_tasks_files():
    """Initialize task tracking files."""
    step(5, "Creating task tracking files")
    
    files_to_create = [
        os.path.join(TASKS_DIR, "active-tasks.jsonl"),
        os.path.join(TASKS_DIR, "violations.jsonl"),
    ]
    
    for f in files_to_create:
        if not os.path.exists(f):
            with open(f, "w", encoding="utf-8") as fp:
                pass
            success(f"Created: {f}")
        else:
            success(f"Already exists (skip): {f}")
    
    return True


def deploy_proposal():
    """Deploy PROPOSAL.md if it exists in skill directory."""
    step(6, "Deploying PROPOSAL.md")
    
    source_proposal = os.path.join(DEPLOY_SKILL_DIR, "references", "PROPOSAL.md")
    dest_proposal = os.path.join(PROJECTS_DIR, "PROPOSAL.md")
    
    if os.path.exists(source_proposal):
        os.makedirs(PROJECTS_DIR, exist_ok=True)
        shutil.copy2(source_proposal, dest_proposal)
        success(f"Deployed: PROPOSAL.md")
    else:
        warning("PROPOSAL.md not found in skill (optional, skip)")
    
    return True


def verify_installation():
    """Run verification tests."""
    step(7, "Running verification tests")
    
    all_pass = True
    
    # Test 1: Check skill files
    log("\n[Test 1] Checking skill files...", Colors.BLUE)
    for skill_name, path in SKILL_FILES.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            success(f"  {skill_name}: {size} bytes")
        else:
            error(f"  {skill_name}: MISSING")
            all_pass = False
    
    # Test 2: Check scripts
    log("\n[Test 2] Checking scripts...", Colors.BLUE)
    for script_name, path in SCRIPT_FILES.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            success(f"  {script_name}: {size} bytes")
        else:
            error(f"  {script_name}: MISSING")
            all_pass = False
    
    # Test 3: Test nodes.py
    log("\n[Test 3] Testing nodes.py...", Colors.BLUE)
    result = run_cmd(f"python3 {SCRIPT_FILES['nodes.py']} node test-deploy-001 research_start '{{\"type\":\"complex\"}}'")
    if result.returncode == 0:
        success("  nodes.py: OK")
    else:
        error(f"  nodes.py: FAILED")
        all_pass = False
    
    # Test 4: Test complex-task-monitor.py
    log("\n[Test 4] Testing complex-task-monitor.py...", Colors.BLUE)
    result = run_cmd(f"python3 {SCRIPT_FILES['complex-task-monitor.py']}")
    if "检查时间" in result.stdout or result.returncode == 0:
        success("  complex-task-monitor.py: OK")
    else:
        warning("  complex-task-monitor.py: needs review")
    
    # Test 5: Check SOUL.md
    log("\n[Test 5] Checking SOUL.md...", Colors.BLUE)
    with open(SOUL_FILE, "r", encoding="utf-8") as f:
        soul_content = f.read()
    if "Superpowers" in soul_content:
        success("  SOUL.md: Contains Superpowers rules")
    else:
        warning("  SOUL.md: Superpowers rules not found")
    
    return all_pass


def print_next_steps():
    """Print post-deployment instructions."""
    log("\n" + "="*50, Colors.GREEN)
    log("Deployment Complete!", Colors.GREEN)
    log("="*50, Colors.GREEN)
    
    print("""
✅ 部署完成！以下已自动完成：
   - 4个核心 Skill 部署
   - 3个脚本部署
   - OpenClaw Hook 部署
   - SOUL.md 规则追加
   - 任务追踪目录初始化

⚠️  以下需要手动执行（OpenClaw API 限制）：

1. 添加 Cron 任务：
   # 每2小时合规检查
   openclaw cron add --name "complex-task-monitor" --every "2h" --session isolated \\
     --message "执行复杂任务合规检查：python3 ~/.openclaw/workspace/scripts/complex-task-monitor.py"

   # 每周日20:00生成违规周报
   openclaw cron add --name "违规周报生成" --cron "0 20 * * 0" --tz "Asia/Shanghai" --session isolated \\
     --message "执行违规周报生成：python3 ~/.openclaw/workspace/scripts/weekly-violation-report.py"

2. 重启 Gateway 使 Hook 生效：
   openclaw gateway restart

3. 一键验证部署状态：
   openclaw hooks list | grep superpowers
   openclaw cron list | grep -E "complex-task-monitor|违规周报"
   python3 ~/.openclaw/workspace/scripts/complex-task-monitor.py

详细说明：~/.openclaw/workspace/skills/superpowers-workflow/SKILL.md
""")


def main():
    log("="*50, Colors.GREEN)
    log("Superpowers Workflow — Deployment Script", Colors.GREEN)
    log(f"Started at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", Colors.BLUE)
    log("="*50, Colors.GREEN)
    
    checks = [
        check_prerequisites,
        cleanup,
        create_directories,
        deploy_skills,
        deploy_scripts,
        deploy_hooks,
        update_soul_md,
        create_tasks_files,
        deploy_proposal,
    ]
    
    for i, check in enumerate(checks):
        if not check():
            error(f"Deployment failed at step {i}")
            sys.exit(1)
    
    log("\n" + "="*50, Colors.BLUE)
    log("Running verification...", Colors.GREEN)
    log("="*50, Colors.BLUE)
    
    if verify_installation():
        print_next_steps()
    else:
        warning("\nVerification found issues. Please review above.")
        warning("The workflow may still work, but check the failed tests.")


if __name__ == "__main__":
    main()
