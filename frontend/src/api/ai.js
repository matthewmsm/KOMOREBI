import { USE_MOCK } from './config';
import { request } from './client';
import { db } from './mockData';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

let nextMockId = 200;

const FIRST_STEP_BY_REASON = {
  too_hard: 'Разбей задачу на 1 действие на 3 минуты и открой нужный файл или лист.',
  too_boring: 'Включи спокойный фон и сделай только первый крошечный шаг без оценки результата.',
  dont_know_where_to_start: 'Выпиши 2 пункта: с чего начать прямо сейчас и какой файл открыть.',
  no_energy: 'Сделай микрошаг на 1–2 минуты сидя/в комфортном темпе, без спешки.',
  afraid_not_to_make_it: 'Сделай черновик на 5 минут — его не обязательно сразу доводить до идеала.',
};

export async function parseText(text) {
  if (!USE_MOCK) {
    return request('POST', '/ai/parse/', { text });
  }
  await delay(500);

  const cleaned = (text || '').trim();
  if (!cleaned) {
    const err = new Error('Пустой текст');
    err.code = 'ai_bad_response';
    throw err;
  }

  const parts = cleaned
    .split(/[\n.;]+/)
    .map((s) => s.trim())
    .filter(Boolean);

  const rawList = parts.length > 0 ? parts : [cleaned];

  return {
    tasks: rawList.map((title, idx) => ({
      temp_id: `tmp-${Date.now()}-${idx}`,
      title,
      difficulty_ai: 'easy',
      difficulty: 'easy',
      estimate_min: 15,
      due_date: null,
      steps: [
        {
          title: 'Сделать первый небольшой шаг по задаче',
          difficulty: 'easy',
          estimate_min: 5,
        },
      ],
    })),
    assumptions: [
      'Длительность и сложность выставлены ориентировочно — их можно поправить перед сохранением.',
    ],
    message: 'Разложил мысли на аккуратные шаги.',
  };
}

export async function getFirstStep(taskId, reason, customTitle = '') {
  if (!USE_MOCK) {
    return request('POST', '/ai/first-step/', {
      task_id: taskId || null,
      reason,
      ...(customTitle ? { title: customTitle } : {}),
    });
  }
  await delay(300);

  const stepTitle =
    FIRST_STEP_BY_REASON[reason] ||
    'Сделай один маленький шаг на 2 минуты, чтобы сдвинуться с места.';

  return {
    step: {
      title: stepTitle,
      difficulty: 'easy',
      estimate_min: 3,
    },
  };
}

export async function savePlan(tasks) {
  if (!USE_MOCK) {
    return request('POST', '/tasks/bulk/', { tasks });
  }
  await delay(300);

  const created = tasks.map((t) => {
    const taskId = nextMockId++;
    const steps = (t.steps || []).map((st, i) => ({
      id: nextMockId++,
      parent: taskId,
      title: typeof st === 'string' ? st : st.title,
      status: 'todo',
      difficulty: st.difficulty || 'easy',
      estimate_min: st.estimate_min ?? 5,
      due_date: null,
      started_at: null,
      completed_at: null,
      _order: i,
    }));

    return {
      id: taskId,
      parent: null,
      title: t.title,
      status: 'todo',
      difficulty_ai: t.difficulty_ai || t.difficulty || 'easy',
      difficulty: t.difficulty || t.difficulty_ai || 'easy',
      estimate_min: t.estimate_min ?? 15,
      due_date: t.due_date || null,
      created_at: new Date().toISOString(),
      started_at: null,
      completed_at: null,
      steps,
    };
  });

  db.tasks.unshift(...created);
  return { tasks: created };
}

export async function createManualTask({ title, difficulty = 'easy', estimate_min = 15 }) {
  if (!USE_MOCK) {
    return request('POST', '/tasks/', { title, difficulty, estimate_min });
  }
  await delay(200);

  const newTask = {
    id: nextMockId++,
    parent: null,
    title,
    status: 'todo',
    difficulty_ai: difficulty,
    difficulty,
    estimate_min,
    due_date: null,
    created_at: new Date().toISOString(),
    started_at: null,
    completed_at: null,
    steps: [],
  };
  db.tasks.unshift(newTask);
  return newTask;
}