import { useEffect, useState } from 'react';
import { getTasks } from '../api/tasks';
import { getPreferences } from '../api/preferences';
import { startSession, finishSession } from '../api/sessions';

const DURATIONS = [5, 15, 25];

const ENERGY_OPTIONS = [
  { value: 'low', label: 'Мало сил' },
  { value: 'normal', label: 'Обычно' },
  { value: 'high', label: 'Много сил' },
];

function formatSeconds(totalSec) {
  const safe = Math.max(0, totalSec);
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export default function Timer({ setBalance }) {
  const [durationMin, setDurationMin] = useState(15);
  const [energy, setEnergy] = useState('normal');
  const [tasks, setTasks] = useState([]);
  const [selectedTaskId, setSelectedTaskId] = useState('');

  const [secondsLeft, setSecondsLeft] = useState(15 * 60);
  const [running, setRunning] = useState(false);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [awaitingFeedback, setAwaitingFeedback] = useState(false);
  const [submittingFeedback, setSubmittingFeedback] = useState(false);

  const [rewardMessage, setRewardMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    getPreferences()
      .then((prefs) => {
        if (prefs && DURATIONS.includes(Number(prefs.default_duration_min))) {
          const defMin = Number(prefs.default_duration_min);
          setDurationMin(defMin);
          setSecondsLeft(defMin * 60);
        }
      })
      .catch(() => {});

    getTasks()
      .then((list) => {
        const openTasks = (Array.isArray(list) ? list : []).filter((t) => t.status !== 'done');
        setTasks(openTasks);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!running) return;

    const intervalId = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(intervalId);
          setRunning(false);
          setAwaitingFeedback(true);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(intervalId);
  }, [running]);

  function handleSelectDuration(mins) {
    if (running) return;
    setDurationMin(mins);
    setSecondsLeft(mins * 60);
    setRewardMessage('');
  }

  async function handleStart() {
    if (running) return;
    setErrorMessage('');
    setRewardMessage('');
    setAwaitingFeedback(false);

    const chosenTask = tasks.find((t) => String(t.id) === String(selectedTaskId)) || null;

    try {
      const session = await startSession({
        task: chosenTask,
        duration_min: durationMin,
        energy,
      });
      setActiveSessionId(session?.id ?? `local-${Date.now()}`);
      setSecondsLeft((prev) => (prev > 0 ? prev : durationMin * 60));
      setRunning(true);
    } catch (err) {
      setErrorMessage('Не удалось запустить сессию. Попробуй ещё раз.');
    }
  }

  function handleFinishClick() {
    setRunning(false);
    setAwaitingFeedback(true);
  }

  async function handleFeedback(helpedValue) {
    if (submittingFeedback) return;
    setSubmittingFeedback(true);
    setErrorMessage('');

    try {
      const result = await finishSession(activeSessionId, helpedValue);
      if (typeof result?.balance === 'number' && typeof setBalance === 'function') {
        setBalance(result.balance);
      }
      setRewardMessage(
        result?.reward?.message || 'Сессия завершена! Прогресс засчитан.'
      );
      setAwaitingFeedback(false);
      setActiveSessionId(null);
      setSecondsLeft(durationMin * 60);
    } catch (err) {
      setErrorMessage('Не удалось сохранить итог сессии. Попробуй ещё раз.');
    } finally {
      setSubmittingFeedback(false);
    }
  }

  return (
    <div>
      <h1>Таймер</h1>

      <div style={{ marginBottom: 14 }}>
        <div style={{ marginBottom: 6 }}>Длительность:</div>
        <div style={{ display: 'flex', gap: 8 }}>
          {DURATIONS.map((mins) => (
            <button
              key={mins}
              type="button"
              disabled={running}
              onClick={() => handleSelectDuration(mins)}
              style={{
                minHeight: 44,
                padding: '0 16px',
                fontWeight: durationMin === mins ? 'bold' : 'normal',
              }}
            >
              {mins} мин
            </button>
          ))}
        </div>
      </div>

      <div style={{ marginBottom: 14 }}>
        <div style={{ marginBottom: 6 }}>Уровень энергии:</div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {ENERGY_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              disabled={running}
              onClick={() => setEnergy(opt.value)}
              style={{
                minHeight: 44,
                padding: '0 14px',
                fontWeight: energy === opt.value ? 'bold' : 'normal',
              }}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div style={{ marginBottom: 18 }}>
        <label style={{ display: 'block', marginBottom: 6 }}>
          Задача (необязательно):
        </label>
        <select
          value={selectedTaskId}
          disabled={running}
          onChange={(e) => setSelectedTaskId(e.target.value)}
          style={{ minHeight: 40, width: '100%', maxWidth: 420 }}
        >
          <option value="">Без привязки к задаче</option>
          {tasks.map((t) => (
            <option key={t.id} value={String(t.id)}>
              {t.title}
            </option>
          ))}
        </select>
      </div>

      <div style={{ fontSize: 48, fontWeight: 'bold', margin: '18px 0' }}>
        {formatSeconds(secondsLeft)}
      </div>

      <div style={{ display: 'flex', gap: 10 }}>
        <button
          type="button"
          onClick={handleStart}
          disabled={running || awaitingFeedback}
          style={{ minHeight: 46, padding: '0 20px' }}
        >
          Старт
        </button>
        <button
          type="button"
          onClick={handleFinishClick}
          disabled={!running && !awaitingFeedback}
          style={{ minHeight: 46, padding: '0 20px' }}
        >
          Закончить
        </button>
      </div>

      {awaitingFeedback && (
        <div
          style={{
            marginTop: 20,
            padding: 14,
            border: '1px solid #ccc',
            borderRadius: 8,
            maxWidth: 460,
          }}
        >
          <p style={{ marginTop: 0 }}>
            <strong>Помогло ли?</strong>
          </p>
          <div style={{ display: 'flex', gap: 8 }}>
            <button
              type="button"
              disabled={submittingFeedback}
              onClick={() => handleFeedback(true)}
              style={{ minHeight: 44, padding: '0 16px' }}
            >
              Да
            </button>
            <button
              type="button"
              disabled={submittingFeedback}
              onClick={() => handleFeedback(false)}
              style={{ minHeight: 44, padding: '0 16px' }}
            >
              Нет
            </button>
            <button
              type="button"
              disabled={submittingFeedback}
              onClick={() => handleFeedback(null)}
              style={{ minHeight: 44, padding: '0 16px' }}
            >
              Пропустить
            </button>
          </div>
        </div>
      )}

      {rewardMessage && <p style={{ marginTop: 14 }}>{rewardMessage}</p>}
      {errorMessage && <p style={{ marginTop: 14 }}>{errorMessage}</p>}
    </div>
  );
}
