import { API_URL } from './config';

// Отправляет запрос на сервер и возвращает ответ в виде объекта.
// method: 'GET', 'POST', 'PATCH' или 'DELETE'; body: объект или ничего.
export async function request(method, path, body) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('token');
  if (token) headers['Authorization'] = `Token ${token}`;

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (response.status === 204) return null; // успешно, тела у ответа нет

  const data = await response.json();
  if (!response.ok) {
    // сервер вернул ошибку: detail, code или ошибки по полям
    const error = new Error(data.detail || 'Ошибка запроса');
    error.code = data.code;
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}
