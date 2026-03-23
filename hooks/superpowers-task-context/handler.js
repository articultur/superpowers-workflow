/**
 * Superpowers Task Context Hook for OpenClaw
 *
 * Injects active task status during agent:bootstrap to remind
 * the model of ongoing complex tasks and workflow state.
 */

const fs = require('fs');
const path = require('path');
const os = require('os');

const TASKS_FILE = path.join(os.homedir(), '.openclaw/workspace/tasks/active-tasks.jsonl');

const handler = async (event) => {
  // Only trigger on agent:bootstrap
  if (event.type !== 'agent' || event.action !== 'bootstrap') {
    return;
  }

  // Skip sub-agent sessions
  const sessionKey = event.sessionKey || '';
  if (sessionKey.includes(':subagent:')) {
    return;
  }

  console.log('[superpowers-task-context] Checking for active tasks...');

  // Check if tasks file exists
  if (!fs.existsSync(TASKS_FILE)) {
    console.log('[superpowers-task-context] No tasks file found, skipping');
    return;
  }

  try {
    // Read active tasks
    const content = fs.readFileSync(TASKS_FILE, 'utf-8');
    const lines = content.trim().split('\n').filter((l) => l.trim());

    const activeTasks = [];
    for (const line of lines) {
      try {
        const task = JSON.parse(line);
        if (task.status === 'active') {
          activeTasks.push(task);
        }
      } catch {
        // Skip invalid JSON lines
      }
    }

    if (activeTasks.length === 0) {
      console.log('[superpowers-task-context] No active tasks found');
      return;
    }

    // Build reminder message
    const reminders = [];
    reminders.push('\n📋 **Superpowers 进行中任务提醒**\n');

    for (const task of activeTasks) {
      const shortId = task.task_id.slice(0, 8);
      reminders.push(`**任务 #${shortId}...**`);
      reminders.push(`  主题: ${task.topic}`);
      reminders.push(`  当前阶段: ${task.current_phase}`);
      reminders.push(`  状态: ${task.status}`);
      reminders.push('');
    }

    reminders.push('⚠️ **提醒**：请确保遵循 Superpowers 流程：');
    reminders.push('- 复杂任务需在设计方案确认后才能执行');
    reminders.push('- 执行计划确认后才能派发 subagent');
    reminders.push('- 每 phase 完成后记录节点到 nodes.jsonl');
    reminders.push('- Human Gate 节点（design_approved/plan_approved）必须存在\n');

    const reminderText = reminders.join('\n');

    // Inject as virtual bootstrap file
    if (Array.isArray(event.context.bootstrapFiles)) {
      event.context.bootstrapFiles.push({
        path: 'SUPERPOWERS_TASK_CONTEXT.md',
        content: reminderText,
        virtual: true,
      });
      console.log(`[superpowers-task-context] Injected ${activeTasks.length} active task(s)`);
    }
  } catch (err) {
    console.error('[superpowers-task-context] Error:', err);
  }
};

module.exports = handler;
module.exports.default = handler;
