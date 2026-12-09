import { USE_MOCK } from './config';
import { request } from './client';
import { db } from './mockData';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function getWallet() {
  if (!USE_MOCK) return request('GET', '/wallet/');
  await delay(200);
  return { balance: db.balance, earned_today: 12 };
}
