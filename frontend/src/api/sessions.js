import { USE_MOCK } from './config';
import { request } from './client';
import { db } from './mockData';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

if (!db.sessions) {
  db.sessions = [];
}
let nextSessionId = 500;

export async function startSession({ task, duration_min, energy }) {
  if (!USE_MOCK) {
    return request('POST', '/sessions/', {
      task_id: task ? task.id : null,
      duration_min,
      energy,
    });
  }
  await delay(200);

  const session = {
    id: nextSessionId++,
    task_id: task ? task.id : null,
    task_title: task ? task.title : null,
    duration_min,
    energy,
    started_at: new Date().toISOString(),
    finished_at: null,
    helped: null,
  };
  db.sessions.push(session);
  return session;
}

export async function finishSession(id, helped) {
  if (!USE_MOCK) {
    return request('POST', `/sessions/${id}/finish/`, { helped });
  }
  await delay(250);

  const session = db.sessions.find((s) => s.id === id);
  if (session) {
    session.finished_at = new Date().toISOString();
    session.helped = helped;
  }

  const rewardAmount = helped === true ? 6 : helped === false ? 3 : 2;
  db.balance += rewardAmount;

  return {
    session,
    reward: {
      amount: rewardAmount,
      message: `Сессия завершена! +${rewardAmount} семечек`,
    },
    balance: db.balance,
  };
}