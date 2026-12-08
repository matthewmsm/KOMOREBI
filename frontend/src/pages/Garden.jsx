import { useEffect, useState } from 'react';
import GardenCanvas from '../garden/GardenCanvas';
import { getGarden, getItems, placeItem } from '../api/garden';

// Тексты ошибок. Финальные формулировки возьмём из листа «Тексты» Арины.
const ERROR_TEXTS = {
  not_enough_seeds: 'Пока не хватает семечек.',
  cell_occupied: 'Эта клетка уже занята.',
  out_of_grid: 'Эта клетка за пределами сада.',
  level_too_low: 'Этот предмет откроется на следующем уровне.',
};

export default function Garden({ balance, setBalance }) {
  const [garden, setGarden] = useState(null);
  const [catalog, setCatalog] = useState([]);
  const [selected, setSelected] = useState(null); // предмет, выбранный в магазине
  const [message, setMessage] = useState('');

  async function load() {
    try {
      const [gardenData, items] = await Promise.all([getGarden(), getItems()]);
      setGarden(gardenData);
      setCatalog(items);
    } catch (e) {
      setMessage('Не удалось загрузить сад. Попробуй обновить страницу.');
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCellClick(cell) {
    if (!selected) {
      setMessage('Выбери предмет в магазине, потом клетку в саду.');
      return;
    }
    try {
      const result = await placeItem(selected.id, cell.x, cell.y);
      setBalance(result.balance);
      setSelected(null);
      setMessage('Готово, предмет в саду!');
      await load();
    } catch (e) {
      setMessage(ERROR_TEXTS[e.code] || 'Не получилось. Попробуй ещё раз.');
    }
  }

  if (!garden) return <p>{message || 'Загрузка...'}</p>;

  const next = garden.next_level;

  return (
    <div>
      <h1>Сад</h1>
      <p>
        Уровень {garden.level}.
        {next && ` До следующего: дней ${next.days_left}, предметов ${next.items_left}.`}
      </p>
      {message && <p>{message}</p>}

      <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap' }}>
        <div style={{ flex: '1 1 400px' }}>
          <GardenCanvas
            items={garden.items}
            placing={selected ? selected.key : null}
            onCellClick={handleCellClick}
          />
        </div>

        <div style={{ flex: '0 0 260px' }}>
          <h3>Магазин</h3>
          {catalog.map((item) => {
            const locked = item.min_garden_level > garden.level;
            const missing = item.price - balance;
            return (
              <button
                key={item.id}
                disabled={locked}
                onClick={() => setSelected(item)}
                style={{
                  display: 'block',
                  width: '100%',
                  margin: '8px 0',
                  fontWeight: selected && selected.id === item.id ? 'bold' : 'normal',
                }}
              >
                {item.name}: {item.price} семечек
                {locked && ` (с уровня ${item.min_garden_level})`}
                {!locked && missing > 0 && ` (ещё ${missing})`}
              </button>
            );
          })}
          {selected && <button onClick={() => setSelected(null)}>Отменить выбор</button>}
        </div>
      </div>
    </div>
  );
}
