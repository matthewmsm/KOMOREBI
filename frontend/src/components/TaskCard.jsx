const STATUS_LABELS = {
  todo: 'Нужно сделать',
  in_progress: 'В процессе',
  done: 'Готово',
  postponed: 'Отложено',
};

const DIFFICULTY_LABELS = {
  easy: 'лёгкое',
  medium: 'среднее',
  hard: 'сложное',
};

export default function TaskCard({ task, onStart, onComplete }) {
  const isDone = task.status === 'done';

  // Собираем строку с подробностями: «Нужно сделать · среднее · ~90 мин · до 2026-11-10»
  const details = [STATUS_LABELS[task.status], DIFFICULTY_LABELS[task.difficulty]];
  if (task.estimate_min) details.push(`~${task.estimate_min} мин`);
  if (task.due_date) details.push(`до ${task.due_date}`);

  return (
    <div
      style={{
        border: '1px solid #ccc',
        borderRadius: 8,
        padding: 12,
        margin: '12px 0',
        opacity: isDone ? 0.6 : 1,
      }}
    >
      <h3>{task.title}</h3>
      <p>{details.join(' · ')}</p>

      {task.steps.length > 0 && (
        <ul>
         {task.steps.map((step) => (
            <li key={step.id}>
              {step.title}{' '}
              {step.status === 'done' ? (
                <span>✓</span>
              ) : (
                <button onClick={() => onComplete(step.id)}>Готово</button>
              )}
            </li>
          ))}
        </ul>
      )}

      {!isDone && (
        <div>
          {task.status === 'todo' && (
            <button onClick={() => onStart(task.id)}>Начать</button>
          )}{' '}
          <button onClick={() => onComplete(task.id)}>Готово</button>
        </div>
      )}
    </div>
  );
}
