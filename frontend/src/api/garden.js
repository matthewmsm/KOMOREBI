import { USE_MOCK } from './config';
import { request } from './client';
import { db } from './mockData';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// ---------- Данные заглушки (формат как в docs/api.md) ----------

const CATALOG = [
  { id: 1, key: 'sprout', name: 'Росток', price: 5, growth_days: 0, min_garden_level: 1 },
  { id: 2, key: 'flowers', name: 'Цветы', price: 10, growth_days: 1, min_garden_level: 1 },
  { id: 3, key: 'bench', name: 'Скамейка', price: 15, growth_days: 0, min_garden_level: 1 },
  { id: 4, key: 'blueberry', name: 'Куст черники', price: 25, growth_days: 3, min_garden_level: 2 },
  { id: 5, key: 'tree', name: 'Дерево', price: 40, growth_days: 7, min_garden_level: 2 },
];

const placed = [
  { id: 7, item: 'sprout', x: 2, y: 3, stage: 2, planted_at: '2026-11-05T09:00:00Z', ready_at: '2026-11-05T09:00:00Z' },
  { id: 8, item: 'sprout', x: 5, y: 5, stage: 2, planted_at: '2026-11-06T09:00:00Z', ready_at: '2026-11-06T09:00:00Z' },
];
let nextId = 100;

// Ошибка в том же виде, в каком её создаёт настоящий клиент (src/api/client.js)
function mockError(code, detail) {
  const error = new Error(detail);
  error.code = code;
  error.status = 400;
  return error;
}

// ---------- Функции для экранов ----------

export async function getItems() {
  if (!USE_MOCK) return request('GET', '/items/');
  await delay(200);
  return CATALOG.map((item) => ({
    ...item,
    owned_count: placed.filter((p) => p. item === item.key).length,
  }));
}

export async function getGarden() {
  if (!USE_MOCK) return request('GET', '/garden/');
  await delay(300);
  return {
    level: 1,
    grid: { cols: 10, rows: 10 },
    items: structuredClone(placed),
    next_level: {
      level: 2,
      min_days: 3,
      days_left: 2,
      min_items: 3,
      items_left: Math.max(3 - placed.length, 0),
    },
  };
}

// Покупает предмет и ставит его на клетку (x, y)
export async function placeItem(itemId, x, y) {
  if (!USE_MOCK) return request('POST', '/garden/items/', { item_id: itemId, x, y });
  await delay(300);
  const item = CATALOG.find((it) => it.id === itemId);
  if (x < 0 || y < 0 || x >= 10 || y >= 10) throw mockError('out_of_grid', 'Клетка вне сада.');
  if (item.min_garden_level > 1) throw mockError('level_too_low', 'Предмет откроется позже.');
  if (placed.some((p) => p.x === x && p.y === y)) throw mockError('cell_occupied', 'Клетка занята.');
  if (db.balance < item.price) throw mockError('not_enough_seeds', 'Недостаточно семечек.');

  db.balance -= item.price;
  const gardenItem = {
    id: nextId++,
    item: item.key,
    x,
    y,
    stage: 2,
    planted_at: new Date().toISOString(),
    ready_at: new Date().toISOString(),
  };
  placed.push(gardenItem);
  return { garden_item: gardenItem, balance: db.balance };
}

// Переносит уже стоящий в саду предмет на клетку (x, y)
export async function moveItem(gardenItemId, x, y) {
  if (!USE_MOCK) {
    return request('PATCH', `/garden/items/${gardenItemId}/move/`, { x, y });
  }
  await delay(200);
  if (x < 0 || y < 0 || x >= 10 || y >= 10) {
    throw mockError('out_of_grid', 'Клетка вне сада.');
  }
  const target = placed.find((p) => p.id === gardenItemId);
  if (!target) {
    throw mockError('not_found', 'Предмет в саду не найден.');
  }
  if (placed.some((p) => p.id !== gardenItemId && p.x === x && p.y === y)) {
    throw mockError('cell_occupied', 'Клетка занята.');
  }

  target.x = x;
  target.y = y;
  return { garden_item: structuredClone(target) };
}
