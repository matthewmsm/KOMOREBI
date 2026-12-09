import { useEffect, useState } from 'react';
import GardenCanvas from '../garden/GardenCanvas';
import { SPRITES } from '../garden/assets';
import * as gardenApi from '../api/garden';

const { getGarden, getItems, placeItem } = gardenApi;
const moveItemApi =
  gardenApi.moveItem ||
  gardenApi.updateGardenItem ||
  gardenApi.updateItemPosition ||
  gardenApi.patchGardenItem ||
  null;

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
  const [movingItem, setMovingItem] = useState(null);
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

  function cancelSelection() {
    setSelected(null);
    setMovingItem(null);
    setMessage('');
  }

  function pluralSeeds(count) {
    const n = Math.abs(Number(count) || 0);
    const mod100 = n % 100;
    if (mod100 >= 11 && mod100 <= 14) return 'семечек';
    const mod10 = n % 10;
    if (mod10 === 1) return 'семечко';
    if (mod10 >= 2 && mod10 <= 4) return 'семечки';
    return 'семечек';
  }

  async function handleCellClick(cell) {
    // 1. Перенос уже стоящего в саду предмета
    if (movingItem) {
      if (cell.x === movingItem.x && cell.y === movingItem.y) {
        setMovingItem(null);
        setMessage('Перенос отменён.');
        return;
      }

      if (cell.occupied) {
        setMessage(ERROR_TEXTS.cell_occupied);
        return;
      }

      const prevItems = garden?.items || [];
      const nextItems = prevItems.map((it) =>
        it.id === movingItem.id ? { ...it, x: cell.x, y: cell.y } : it
      );

      setGarden((prev) => (prev ? { ...prev, items: nextItems } : prev));
      setMovingItem(null);
      setMessage('Предмет перемещён.');

      if (typeof moveItemApi === 'function') {
        try {
          await moveItemApi(movingItem.id, cell.x, cell.y);
          await load();
        } catch (e) {
          setGarden((prev) => (prev ? { ...prev, items: prevItems } : prev));
          setMessage(ERROR_TEXTS[e?.code] || 'Не удалось сохранить новую позицию.');
        }
      }
      return;
    }

    // 2. Посадка выбранного в магазине предмета
    if (selected) {
      const currentBalance = balance ?? 0;

      if (selected.min_garden_level > (garden?.level ?? 1)) {
        setSelected(null);
        setMessage(ERROR_TEXTS.level_too_low);
        return;
      }

      if (currentBalance < selected.price) {
        const missing = selected.price - currentBalance;
        setSelected(null);
        setMessage(`Скоро хватит! Осталось собрать ${missing} ${pluralSeeds(missing)}`);
        return;
      }

      if (cell.occupied) {
        setMessage(ERROR_TEXTS.cell_occupied);
        return;
      }

      try {
        const result = await placeItem(selected.id, cell.x, cell.y);
        const nextBalance =
          typeof result?.balance === 'number' ? result.balance : currentBalance - selected.price;
        setBalance(nextBalance);

        if (nextBalance < selected.price) {
          setSelected(null);
        }

        setMessage('Посадили! Растение уже в твоём саду');
        await load();
      } catch (e) {
        if (e?.code === 'not_enough_seeds') {
          const missing = Math.max(selected.price - currentBalance, 1);
          setSelected(null);
          setMessage(`Скоро хватит! Осталось собрать ${missing} ${pluralSeeds(missing)}`);
          return;
        }
        setMessage(ERROR_TEXTS[e?.code] || 'Не получилось. Попробуй ещё раз.');
      }
      return;
    }

    // 3. Выбор предмета на поле для переноса
    if (cell.occupied && cell.item) {
      setMovingItem(cell.item);
      setMessage('Выбери свободную клетку, куда перенести предмет.');
      return;
    }

    setMessage('Выбери предмет в магазине или кликни по предмету в саду, чтобы его подвинуть.');
  }

  function handleSelectItem(item) {
    setMovingItem(null);
    const currentBalance = balance ?? 0;
    const locked = item.min_garden_level > (garden?.level ?? 1);
    const notEnough = currentBalance < item.price;

    if (locked) {
      setSelected(null);
      setMessage(ERROR_TEXTS.level_too_low);
      return;
    }

    if (notEnough) {
      const missing = item.price - currentBalance;
      setSelected(null);
      setMessage(`Скоро хватит! Осталось собрать ${missing} ${pluralSeeds(missing)}`);
      return;
    }

    setSelected((prev) => (prev && prev.id === item.id ? null : item));
    setMessage('');
  }

  function pluralWord(count, one, few, many) {
    const n = Math.abs(Number(count) || 0);
    const mod100 = n % 100;
    if (mod100 >= 11 && mod100 <= 14) return many;
    const mod10 = n % 10;
    if (mod10 === 1) return one;
    if (mod10 >= 2 && mod10 <= 4) return few;
    return many;
  }

  function pluralSeeds(count) {
     return pluralWord(count, 'семечко', 'семечки', 'семечек');
  }

  function pluralDays(count) {
    return pluralWord(count, 'день', 'дня', 'дней');
  }

  function pluralUniqueItems(count) {
    return pluralWord(count, 'уникальный предмет', 'уникальных предмета', 'уникальных предметов');
  }

  if (!garden) return <p>{message || 'Загрузка...'}</p>;

  const next = garden.next_level;
  const canPlaceSelected =
    selected &&
    selected.min_garden_level <= garden.level &&
    (balance ?? 0) >= selected.price;

  return (
    <div>
      <h1>Сад</h1>
      {next ? (
        <div
          style={{
            margin: '10px 0 12px',
            padding: '12px 16px',
            borderRadius: 14,
            background: '#f7f3ea',
            border: '1px solid #dfd5c3',
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 10,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span
              style={{
                padding: '2px 9px',
                borderRadius: 999,
                background: '#e5f0e2',
                color: '#275c2b',
                fontWeight: 600,
                fontSize: 13,
              }}
            >
              Уровень {garden.level}
            </span>
            <span style={{ fontWeight: 600 }}>До {next.level} уровня осталось:</span>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, fontSize: 14 }}>
            <span>
              <strong>{next.days_left}</strong> {pluralDays(next.days_left)}
            </span>
            <span>&</span>
            <span>
              <strong>{next.items_left}</strong> {pluralUniqueItems(next.items_left)}
            </span>
          </div>
        </div>
      ) : (
        <div
          style={{
            margin: '10px 0 12px',
            padding: '12px 16px',
            borderRadius: 14,
            background: '#eef6ec',
            border: '1px solid #c7e0c2',
            fontWeight: 600,
          }}
        >
          Уровень сада {garden.level} — достигнут максимальный уровень!
        </div>
      )}

      {message && (
        <div
          role="status"
          style={{
            margin: '0 0 14px',
            padding: '10px 14px',
            borderRadius: 12,
            background: '#fff8eb',
            border: '1px solid #edd4a4',
            color: '#5c4318',
            fontSize: 14,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 12,
          }}
        >
          <span>{message}</span>
          <button
            type="button"
            onClick={() => setMessage('')}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              fontSize: 27,
              lineHeight: 1,
              padding: '0 4px',
              color: 'inherit',
            }}
            aria-label="Скрыть уведомление"
          >
            ×
          </button>
        </div>
      )}

      <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap' }}>
        <div style={{ flex: '1 1 400px' }}>
          <GardenCanvas
            items={garden.items || []}
            placing={canPlaceSelected ? selected.key : null}
            movingItem={movingItem}
            onCellClick={handleCellClick}
            onCancelAction={cancelSelection}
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
                <div style={{ display: 'flex', flexDirection: 'column', gap: 2, lineHeight: 1.3 }}>
                  <div>
                    {item.name}: {item.price} {pluralSeeds(item.price)}
                  </div>
                  <small style={{ display: 'block' }}>
                    В саду: {item.owned_count ?? 0} шт.
                  </small>
                  {locked && (
                    <small style={{ display: 'block' }}>
                      (открывается с уровня {item.min_garden_level})
                    </small>
                  )}
                  {!locked && missing > 0 && (
                    <small style={{ display: 'block' }}>
                      (доступно ещё {missing})
                    </small>
                  )}
                </div>
              </button>
            );
          })}

          {selected && (
            <button onClick={() => setSelected(null)} style={{ marginTop: 4 }}>
              Отменить выбор
            </button>
          )}

          {movingItem && (
            <button
              onClick={() => {
                setMovingItem(null);
                setMessage('Перенос отменён.');
              }}
              style={{ marginTop: 4, marginLeft: selected ? 8 : 0 }}
            >
              Отменить перенос
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
