import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  parseText,
  getFirstStep,
  savePlan,
  createManualTask,
} from '../api/ai';
import { getTasks } from '../api/tasks';

const REASONS = [
  { value: 'too_hard', label: 'Слишком сложно' },
  { value: 'too_boring', label: 'Слишком скучно' },
  { value: 'dont_know_where_to_start', label: 'Не знаю, с чего начать' },
  { value: 'no_energy', label: 'Нет сил' },
  { value: 'afraid_not_to_make_it', label: 'Боюсь не успеть / не сделать как надо' },
];

const DIFFICULTY_OPTIONS = [
  { value: 'easy', label: 'Лёгкое' },
  { value: 'medium', label: 'Среднее' },
  { value: 'hard', label: 'Сложное' },
];

export default function Dialog() {
  const navigate = useNavigate();

  // Разбор хаоса через ИИ
  const [inputText, setInputText] = useState('');
  const [parsing, setParsing] = useState(false);
  const [savingPlan, setSavingPlan] = useState(false);
  const [draftTasks, setDraftTasks] = useState([]);
  const [assumptions, setAssumptions] = useState([]);
  const [statusMessage, setStatusMessage] = useState('');
  const [fallbackMode, setFallbackMode] = useState(false);

  // Ручное добавление одной задачи
  const [manualTitle, setManualTitle] = useState('');
  const [manualDifficulty, setManualDifficulty] = useState('easy');
  const [manualEstimate, setManualEstimate] = useState(15);
  const [addingManual, setAddingManual] = useState(false);

  // Блок «Мне трудно начать»
  const [existingTasks, setExistingTasks] = useState([]);
  const [selectedTaskId, setSelectedTaskId] = useState('');
  const [customTaskTitle, setCustomTaskTitle] = useState('');
  const [reason, setReason] = useState('dont_know_where_to_start');
  const [loadingStep, setLoadingStep] = useState(false);
  const [proposedStep, setProposedStep] = useState(null);
  const [stepNotice, setStepNotice] = useState('');

  useEffect(() => {
    getTasks()
      .then((list) => {
        const active = (Array.isArray(list) ? list : []).filter((t) => t.status !== 'done');
        setExistingTasks(active);
        if (active.length > 0) {
          setSelectedTaskId(String(active[0].id));
        }
      })
      .catch(() => {});
  }, []);

  async function handleParse(e) {
    e.preventDefault();
    if (parsing) return;

    setParsing(true);
    setStatusMessage('ИИ думает...');
    setFallbackMode(false);

    try {
      const data = await parseText(inputText);
      const parsedTasks = Array.isArray(data?.tasks) ? data.tasks : [];
      setDraftTasks(
        parsedTasks.map((t, idx) => ({
          ...t,
          _key: t.temp_id || `${Date.now()}-${idx}`,
          title: t.title || '',
          difficulty: t.difficulty || t.difficulty_ai || 'easy',
          estimate_min: t.estimate_min ?? 15,
          steps: (Array.isArray(t.steps) ? t.steps : []).map((st, sIdx) => ({
            _skey: `${idx}-${sIdx}-${Date.now()}`,
            title: typeof st === 'string' ? st : st.title || '',
            difficulty: st?.difficulty || 'easy',
            estimate_min: st?.estimate_min ?? 5,
          })),
        }))
      );
      setAssumptions(Array.isArray(data?.assumptions) ? data.assumptions : []);
      setStatusMessage(data?.message || '');
    } catch (err) {
      setFallbackMode(true);
      setStatusMessage('Не получилось разобрать. Добавь дела вручную, так тоже можно');
    } finally {
      setParsing(false);
    }
  }

  function handleUpdateDraft(key, patch) {
    setDraftTasks((prev) =>
      prev.map((item) => (item._key === key ? { ...item, ...patch } : item))
    );
  }

  function handleRemoveDraft(key) {
    setDraftTasks((prev) => prev.filter((item) => item._key !== key));
  }

  function handleEditStep(taskKey, stepKey, nextTitle) {
    setDraftTasks((prev) =>
      prev.map((item) =>
        item._key === taskKey
          ? {
              ...item,
              steps: item.steps.map((st) =>
                st._skey === stepKey ? { ...st, title: nextTitle } : st
              ),
            }
          : item
      )
    );
  }

  function handleMoveStep(taskKey, stepIndex, direction) {
    setDraftTasks((prev) =>
      prev.map((item) => {
        if (item._key !== taskKey) return item;
        const currentSteps = item.steps || [];
        const targetIndex = stepIndex + direction;

        if (stepIndex < 0 || stepIndex >= currentSteps.length) return item;
        if (targetIndex < 0 || targetIndex >= currentSteps.length) return item;

        const nextSteps = currentSteps.map((st, idx) => ({
          ...st,
          _skey: st._skey || `${item._key}-step-${idx}`,
        }));

        const temp = nextSteps[stepIndex];
        nextSteps[stepIndex] = nextSteps[targetIndex];
        nextSteps[targetIndex] = temp;

        return {
          ...item,
          steps: nextSteps,
        };
      })
    );
  }

  function handleRemoveStep(taskKey, stepKey) {
    setDraftTasks((prev) =>
      prev.map((item) =>
        item._key === taskKey
          ? { ...item, steps: item.steps.filter((st) => st._skey !== stepKey) }
          : item
      )
    );
  }

  function handleAddEmptyStep(taskKey) {
    setDraftTasks((prev) =>
      prev.map((item) =>
        item._key === taskKey
          ? {
              ...item,
              steps: [
                ...item.steps,
                {
                  _skey: `st-${Date.now()}-${Math.random()}`,
                  title: '',
                  difficulty: 'easy',
                  estimate_min: 5,
                },
              ],
            }
          : item
      )
    );
  }

  async function handleSavePlan() {
    if (savingPlan || draftTasks.length === 0) return;

    const validTasks = draftTasks
      .map((t) => ({
        title: t.title.trim(),
        difficulty: t.difficulty || 'easy',
        difficulty_ai: t.difficulty_ai || t.difficulty || 'easy',
        estimate_min: Number(t.estimate_min) || 15,
        due_date: t.due_date || null,
        steps: (t.steps || [])
          .map((st) => ({
            title: (typeof st === 'string' ? st : st.title || '').trim(),
            difficulty: st.difficulty || 'easy',
            estimate_min: Number(st.estimate_min) || 5,
          }))
          .filter((st) => st.title.length > 0),
      }))
      .filter((t) => t.title.length > 0);

    if (validTasks.length === 0) return;

    setSavingPlan(true);
    try {
      await savePlan(validTasks);
      navigate('/journal');
    } catch (err) {
      setStatusMessage('Не удалось сохранить план. Попробуй ещё раз.');
    } finally {
      setSavingPlan(false);
    }
  }

  async function handleAddManualTask(e) {
    e.preventDefault();
    if (!manualTitle.trim() || addingManual) return;
    setAddingManual(true);
    try {
      const created = await createManualTask({
        title: manualTitle.trim(),
        difficulty: manualDifficulty,
        estimate_min: Number(manualEstimate) || 15,
      });
      setManualTitle('');
      setManualDifficulty('easy');
      setManualEstimate(15);
      setExistingTasks((prev) => [created, ...prev]);
      setSelectedTaskId(String(created.id));
      setStatusMessage('Задача добавлена в журнал.');
    } catch (err) {
      setStatusMessage('Не получилось добавить задачу. Попробуй ещё раз.');
    } finally {
      setAddingManual(false);
    }
  }

  async function handleRequestFirstStep(e) {
    e.preventDefault();
    if (loadingStep) return;

    const taskIdNum = selectedTaskId ? Number(selectedTaskId) : null;
    if (!taskIdNum && !customTaskTitle.trim()) {
      setStepNotice('Выбери задачу из списка или напиши её название.');
      return;
    }

    setLoadingStep(true);
    setStepNotice('');
    try {
      const res = await getFirstStep(taskIdNum, reason, customTaskTitle.trim());
      const stepObj = res?.step
        ? typeof res.step === 'string'
          ? { title: res.step, difficulty: 'easy', estimate_min: 3 }
          : res.step
        : null;
      setProposedStep(stepObj);
    } catch (err) {
      setStepNotice('Пока не удалось подобрать шаг. Попробуй ещё раз.');
    } finally {
      setLoadingStep(false);
    }
  }

  function handleAddStepToTask() {
    if (!proposedStep) return;
    const stepTitle = proposedStep.title || proposedStep;

    if (selectedTaskId) {
      const targetId = Number(selectedTaskId);
      const existsInDraft = draftTasks.some((t) => t.id === targetId);
      if (existsInDraft) {
        setDraftTasks((prev) =>
          prev.map((t) =>
            t.id === targetId
              ? {
                  ...t,
                  steps: [
                    ...(t.steps || []),
                    { _skey: `st-${Date.now()}`, title: stepTitle, difficulty: 'easy', estimate_min: 3 },
                  ],
                }
              : t
          )
        );
      }
      setStepNotice(`Шаг «${stepTitle}» добавлен к выбранной задаче.`);
    } else if (customTaskTitle.trim()) {
      setDraftTasks((prev) => [
        ...prev,
        {
          _key: `custom-${Date.now()}`,
          title: customTaskTitle.trim(),
          difficulty: 'easy',
          estimate_min: 15,
          steps: [{ _skey: `st-${Date.now()}`, title: stepTitle, difficulty: 'easy', estimate_min: 3 }],
        },
      ]);
      setStepNotice(`Создана черновая задача с шагом «${stepTitle}».`);
    }

    setProposedStep(null);
  }

  return (
    <div className="page-container">
      <h1>Диалог</h1>

      <div className="card">
        <form onSubmit={handleParse}>
          <textarea
            placeholder="Расскажи, что у тебя в голове..."
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            disabled={parsing}
          />
          <div className="btn-row" style={{ marginTop: 12 }}>
            <button type="submit" disabled={parsing}>
              {parsing ? 'ИИ думает...' : 'Разобрать'}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setFallbackMode((prev) => !prev)}
            >
              {fallbackMode ? 'Скрыть ручной ввод' : '+ Добавить задачу вручную'}
            </button>
          </div>
        </form>

        {statusMessage && (
          <p className="soft-banner" role="status" style={{ marginTop: 12 }}>
            {statusMessage}
          </p>
        )}
      </div>

      {fallbackMode && (
        <form onSubmit={handleAddManualTask} className="card" style={{ marginTop: 16 }}>
          <h3>Быстрое добавление задачи</h3>
          <div className="form-row">
            <input
              type="text"
              placeholder="Название дела"
              value={manualTitle}
              onChange={(e) => setManualTitle(e.target.value)}
              style={{ flex: '1 1 240px' }}
            />
            <select
              value={manualDifficulty}
              onChange={(e) => setManualDifficulty(e.target.value)}
            >
              {DIFFICULTY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              max={240}
              value={manualEstimate}
              onChange={(e) => setManualEstimate(e.target.value)}
              title="Минуты"
              style={{ width: 90 }}
            />
            <button type="submit" disabled={addingManual}>
              {addingManual ? 'Сохраняем...' : 'Добавить'}
            </button>
          </div>
        </form>
      )}

      {draftTasks.length > 0 && (
        <div className="section-block">
          <h2>Предложенный план с возможностью редактирования</h2>

          {assumptions.length > 0 && (
            <div className="soft-banner" style={{ marginBottom: 16 }}>
              <ul style={{ margin: 0, paddingLeft: 20 }}>
                {assumptions.map((a, idx) => (
                  <li key={idx}>{a}</li>
                ))}
              </ul>
            </div>
          )}

          {draftTasks.map((item) => (
            <div key={item._key} className="card" style={{ marginBottom: 16 }}>
              <div className="form-row">
                <input
                  type="text"
                  value={item.title}
                  onChange={(e) => handleUpdateDraft(item._key, { title: e.target.value })}
                  style={{ flex: '1 1 240px' }}
                />
                <select
                  value={item.difficulty || 'easy'}
                  onChange={(e) => handleUpdateDraft(item._key, { difficulty: e.target.value })}
                >
                  {DIFFICULTY_OPTIONS.map((opt) => (<option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min={1}
                  max={480}
                  value={item.estimate_min ?? 15}
                  onChange={(e) =>
                    handleUpdateDraft(item._key, { estimate_min: Number(e.target.value) })
                  }
                  style={{ width: 85 }}
                />
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => handleRemoveDraft(item._key)}
                >
                  Удалить
                </button>
              </div>

              <div style={{ marginTop: 12 }}>
                <div className="small-text" style={{ marginBottom: 6 }}>
                  Шаги:
                </div>
                {(item.steps || []).map((st, sIdx) => (
                  <div
                    key={st._skey || `${item._key}-step-${sIdx}`}
                    className="form-row"
                    style={{ marginBottom: 8 }}
                  >
                    <input
                      type="text"
                      placeholder="Текст шага"
                      value={st.title}
                      onChange={(e) => handleEditStep(item._key, st._skey, e.target.value)}
                      style={{ flex: 1 }}
                    />
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => handleMoveStep(item._key, sIdx, -1)}
                      disabled={sIdx === 0}
                      title="Вверх"
                    >
                      ↑
                    </button>
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => handleMoveStep(item._key, sIdx, 1)}
                      disabled={sIdx === (item.steps || []).length - 1}
                      title="Вниз"
                    >
                      ↓
                    </button>
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => handleRemoveStep(item._key, st._skey)}
                    >
                      ✕
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => handleAddEmptyStep(item._key)}
                >
                  + Добавить шаг
                </button>
              </div>
            </div>
          ))}

          <button type="button" onClick={handleSavePlan} disabled={savingPlan}>
            {savingPlan ? 'Сохраняем...' : 'Сохранить план'}
          </button>
        </div>
      )}

      <section className="section-block card">
        <h2>Мне трудно начать</h2>
        <form onSubmit={handleRequestFirstStep}>
          <div style={{ marginBottom: 12 }}>
            <label style={{ display: 'block', marginBottom: 6 }}>Задача из списка</label>
            <select
              value={selectedTaskId}
              onChange={(e) => setSelectedTaskId(e.target.value)}
            >
              <option value="">— Или ввести своё название ниже —</option>
              {existingTasks.map((t) => (
                <option key={t.id} value={String(t.id)}>
                  {t.title}
                </option>
              ))}
            </select>
          </div>

          {!selectedTaskId && (
            <div style={{ marginBottom: 12 }}>
              <label style={{ display: 'block', marginBottom: 6 }}>Название задачи</label>
              <input
                type="text"
                placeholder="Например, начать курсовую"
                value={customTaskTitle}
                onChange={(e) => setCustomTaskTitle(e.target.value)}
              />
            </div>
          )}

          <div style={{ marginBottom: 16 }}>
            <label style={{ display: 'block', marginBottom: 6 }}>Почему сложно начать</label>
            <select value={reason} onChange={(e) => setReason(e.target.value)}>
              {REASONS.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>

          <button type="submit" disabled={loadingStep}>
            {loadingStep ? 'Подбираем шаг...' : 'Подобрать первый шаг'}
          </button>
        </form>

        {stepNotice && <p className="soft-banner" style={{ marginTop: 12 }}>{stepNotice}</p>}

        {proposedStep && (
          <div className="soft-banner" style={{ marginTop: 12 }}>
            <p style={{ marginTop: 0 }}>
              <strong>Микрошаг:</strong> {proposedStep.title || proposedStep}
            </p>
            <button type="button" onClick={handleAddStepToTask}>
              Добавить шаг в задачу
            </button>
          </div>
        )}
      </section>
    </div>
  );
}

