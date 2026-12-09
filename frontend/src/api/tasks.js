import { USE_MOCK } from './config';
import { request } from './client';
import { db } from './mockData';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Награды в заглушке придуманы для проверки экрана.
// В настоящем приложении размер награды считает сервер.
const MOCK_REWARD = { easy: 2, medium: 5, hard: 10 };

// Ищет задачу или шаг по номеру
function findTask(id) {
  for (const task of db.tasks) {
    if (task.id === id) return task;
    const step = task.steps.find((s) => s.id === id);
    if (step) return step;
  }
  return null;
}

export async function getTasks() {
  if (!USE_MOCK) return request('GET', '/tasks/');
  await delay(300);
  return structuredClone(db.tasks);
}

export async function startTask(id) {
  if (!USE_MOCK) return request('POST', `/tasks/${id}/start/`);
  await delay(200);
  const task = findTask(id);
  task.status = 'in_progress';
  task.started_at = task.started_at || new Date().toISOString();
  return structuredClone(task);
}

export async function completeTask(id) {
  if (!USE_MOCK) return request('POST', `/tasks/${id}/complete/`);
  await delay(200);
  const task = findTask(id);
  task.status = 'done';
  task.completed_at = new Date().toISOString();
  const amount = MOCK_REWARD[task.difficulty] || 2;
  db.balance += amount;
  return {
    task: structuredClone(task),
    reward: {
      amount,
      reason: task.parent ? 'step_done' : 'task_done',
      message: `Готово! +${amount} семечек`,
      limited: false,
    },
    balance: db.balance,
  };
}
