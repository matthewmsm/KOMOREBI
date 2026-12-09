import { USE_MOCK } from './config';
import { request } from './client';
import { db } from './mockData';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

if (!db.preferences) {
  db.preferences = {
    reminders_enabled: true,
    adaptation_enabled: true,
    default_duration_min: 15,
  };
}

if (typeof db.visitedOnce !== 'boolean') {
  db.visitedOnce = false;
}

export async function getPreferences() {
  if (!USE_MOCK) {
    return request('GET', '/preferences/');
  }
  await delay(200);
  return { ...db.preferences };
}

export async function updatePreferences(patch) {
  if (!USE_MOCK) {
    return request('PATCH', '/preferences/', patch);
  }
  await delay(200);
  db.preferences = { ...db.preferences, ...patch };
  return { ...db.preferences };
}

export async function checkVisit() {
  if (!USE_MOCK) {
    return request('POST', '/visit/');
  }
  await delay(150);

  if (!db.visitedOnce) {
    db.visitedOnce = true;
    return {
      welcome_back: false,
      message: '',
      balance: db.balance,
    };
  }

  return {
    welcome_back: true,
    message: 'С возвращением! Выберем один спокойный шаг на сегодня?',
    balance: db.balance,
  };
}