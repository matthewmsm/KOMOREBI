import { useEffect, useState } from 'react';
import { getPreferences, updatePreferences } from '../api/preferences';

const DURATIONS = [5, 15, 25];

export default function Settings() {
  const [remindersEnabled, setRemindersEnabled] = useState(true);
  const [adaptationEnabled, setAdaptationEnabled] = useState(true);
  const [defaultDurationMin, setDefaultDurationMin] = useState(15);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    getPreferences()
      .then((prefs) => {
        if (!prefs) return;
        setRemindersEnabled(Boolean(prefs.reminders_enabled));
        setAdaptationEnabled(Boolean(prefs.adaptation_enabled));
        if (DURATIONS.includes(Number(prefs.default_duration_min))) {
          setDefaultDurationMin(Number(prefs.default_duration_min));
        }
      })
      .catch(() => {
        setNotice('Не удалось загрузить настройки.');
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  async function persistPatch(patch) {
    setSaving(true);
    setNotice('');
    try {
      const updated = await updatePreferences(patch);
      if (updated) {
        if (typeof updated.reminders_enabled === 'boolean') {
          setRemindersEnabled(updated.reminders_enabled);
        }
        if (typeof updated.adaptation_enabled === 'boolean') {
          setAdaptationEnabled(updated.adaptation_enabled);
        }
        if (DURATIONS.includes(Number(updated.default_duration_min))) {
          setDefaultDurationMin(Number(updated.default_duration_min));
        }
      }
      setNotice('Настройки сохранены.');
    } catch (err) {
      setNotice('Не удалось сохранить настройки. Попробуй ещё раз.');
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleReminders(e) {
    const nextVal = e.target.checked;
    setRemindersEnabled(nextVal);
    await persistPatch({ reminders_enabled: nextVal });
  }

  async function handleToggleAdaptation(e) {
    const nextVal = e.target.checked;
    setAdaptationEnabled(nextVal);
    await persistPatch({ adaptation_enabled: nextVal });
  }

  async function handleDurationChange(mins) {
    setDefaultDurationMin(mins);
    await persistPatch({ default_duration_min: mins });
  }

  if (loading) return <p>Загрузка...</p>;

  return (
    <div style={{ maxWidth: 520 }}>
      <h1>Настройки</h1>

      <div style={{ marginBottom: 14 }}>
        <label style={{ display: 'flex', alignItems: 'center', gap: 10, minHeight: 44 }}>
          <input
            type="checkbox"
            checked={remindersEnabled}
            disabled={saving}
            onChange={handleToggleReminders}
          />
          <span>Напоминания</span>
        </label>
      </div>

      <div style={{ marginBottom: 18 }}>
        <label style={{ display: 'flex', alignItems: 'center', gap: 10, minHeight: 44 }}>
          <input
            type="checkbox"
            checked={adaptationEnabled}
            disabled={saving}
            onChange={handleToggleAdaptation}
          />
          <span>Персонализация</span>
        </label>
      </div>

      <div style={{ marginBottom: 14 }}>
        <div style={{ marginBottom: 6 }}>Длительность сессии по умолчанию:</div>
        <div style={{ display: 'flex', gap: 8 }}>
          {DURATIONS.map((mins) => (
            <button
              key={mins}
              type="button"
              disabled={saving}
              onClick={() => handleDurationChange(mins)}
              style={{
                minHeight: 44,
                padding: '0 16px',
                fontWeight: defaultDurationMin === mins ? 'bold' : 'normal',
              }}
            >
              {mins} мин
            </button>
          ))}
        </div>
      </div>

      {notice && <p>{notice}</p>}
    </div>
  );
}
