import { useEffect, useState } from 'react';
import GardenCanvas from '../garden/GardenCanvas';
import { SPRITES } from '../garden/assets';
import { getGarden, getItems, placeItem } from '../api/garden';

const ERROR_TEXTS = {
  not_enough_seeds: 'Пока не хватает семечек.',
  cell_occupied: 'Эта клетка уже занята.',
  out_of_grid: 'Эта клетка за пределами сада.',
  level_too_low: 'Этот предмет откроется на следующем уровне.',
};

export default function Garden({ balance, setBalance }) {
  const [garden, setGarden] = useState(null);
  const [catalog, setCatalog] = useState([]);
  const [selected, setSelected] = useState(null);
  const [message, setMessage] = useState('');

  async function load() {
    try {
      const [gardenData, items] = await Promise.all([getGarden(), getItems()]);
      setGarden(gardenData);
      setCatalog(Array.isArray(items) ? items : items.items || []);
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

    const currentBalance = balance ?? 0;
    if (selected.min_garden_level > (garden?.level ?? 1)) {
      setMessage(ERROR_TEXTS.level_too_low);
      return;
    }

    if (cell.occupied) {
      setMessage(ERROR_TEXTS.cell_occupied);
      return;
    }

    if (currentBalance < selected.price) {
      const missing = selected.price - currentBalance;
      setMessage(`Скоро хватит! Осталось собрать ${missing} семечек`);
      return;
    }

    try {
      const result = await placeItem(selected.id, cell.x, cell.y);
      const nextBalance = typeof result?.balance === 'number' ? result.balance : currentBalance - selected.price;
      setBalance(nextBalance);

      if (nextBalance < selected.price) {
        setSelected(null);
      }

      setMessage('Посадили! Растение уже в твоём саду');
      await load();
    } catch (e) {
      if (e?.code === 'not_enough_seeds') {
        const missing = Math.max(selected.price - currentBalance, 1);
        setMessage(`Скоро хватит! Осталось собрать ${missing} семечек`);
        return;
      }
      setMessage(ERROR_TEXTS[e?.code] || 'Не получилось. Попробуй ещё раз.');
    }
  }

  function handleSelectItem(item) {
    setSelected(item);
    const currentBalance = balance ?? 0;
    if (item.min_garden_level <= (garden?.level ?? 1) && currentBalance < item.price) {
      const missing = item.price - currentBalance;
      setMessage(`Скоро хватит! Осталось собрать ${missing} семечек`);
    } else {
      setMessage('');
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
            items={garden.items || []}
            placing={selected ? selected.key : null}
            onCellClick={handleCellClick}
          />
        </div>

        <div style={{ flex: '0 0 280px' }}>
          <h3>Магазин</h3>
          {catalog.map((item) => {
            const locked = item.min_garden_level > garden.level;
            const currentBalance = balance ?? 0;
            const missing = item.price - currentBalance;
            const spriteFile = SPRITES[item.key];
            const isSelected = selected && selected.id === item.id;

            return (
              <button
                key={item.id}
                disabled={locked}
                onClick={() => handleSelectItem(item)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  width: '100%',
     	    margin: '8px 0',
                  padding: '8px 10px',
                  textAlign: 'left',
                  fontWeight: isSelected ? 'bold' : 'normal',
                }}
              >
                {spriteFile && (
                  <img
                    src={`/sprites/${spriteFile}`}
                    alt={item.name}
                    width={28}
                    height={28}
                    style={{ objectFit: 'contain', flexShrink: 0 }}
                  />
                )}
                <span style={{ display: 'block' }}>
                  <span>
                    {item.name}: {item.price} семечек
                  </span>
                  <br/>
                  <small>В саду: {item.owned_count ?? 0} шт.</small>
                  {locked && (
                    <>
                       <br/>
                       <small>(с уровня {item.min_garden_level})</small>
                    </>
                  )}
                  {!locked && missing > 0 && (
                    <>
                      <br/>
                      <small>(ещё {missing})</small>
                    </>
                  )}
                </span>
              </button>
            );
          })}

          {selected && (
            <button onClick={() => setSelected(null)} style={{ marginTop: 4 }}>
              Отменить выбор
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
