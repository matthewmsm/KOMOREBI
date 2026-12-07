import { useEffect, useState } from 'react';
import { getTasks, startTask, completeTask } from '../api/tasks';
import TaskCard from '../components/TaskCard';

export default function Journal({ setBalance }) {
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  async function loadTasks() {
    try {
      const data = await getTasks();
      setTasks(data);
      setError('');
    } catch (e) {
      setError('Не удалось загрузить задачи. Попробуй обновить страницу.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTasks();
  }, []);

  async function handleStart(id) {
    try {
      await startTask(id);
      await loadTasks();
    } catch (e) {
      setError('Не получилось начать задачу. Попробуй ещё раз.');
    }
  }

  async function handleComplete(id) {
    try {
      const result = await completeTask(id);
      setBalance(result.balance);
      setMessage(result.reward.message);
      await loadTasks();
    } catch (e) {
      setError('Не получилось отметить задачу. Попробуй ещё раз.');
    }
  }

  if (loading) return <p>Загрузка...</p>;

  return (
    <div>
      <h1>Журнал квестов</h1>
      {message && <p>{message}</p>}
      {error && <p>{error}</p>}
      {tasks.length === 0 && (
        <p>Пока задач нет. Расскажи, что у тебя в голове, на экране «Диалог».</p>
      )}
      {tasks.map((task) => (
        <TaskCard
          key={task.id}
          task={task}
          onStart={handleStart}
          onComplete={handleComplete}
        />
      ))}
    </div>
  );
}
