import { useEffect, useRef } from 'react';
import { createGarden } from './gardenGame';

// Компонент-обёртка: показывает сад (Phaser) внутри страницы React.
// items: список предметов сада, placing: ключ выбранного предмета или null,
// onCellClick: функция, которую вызываем при клике по клетке.
export default function GardenCanvas({ items, placing, onCellClick }) {
  const containerRef = useRef(null);
  const gardenRef = useRef(null);

  // Всегда держим свежую версию функции, чтобы игра не использовала устаревшую
  const onCellClickRef = useRef(onCellClick);
  onCellClickRef.current = onCellClick;

  // Создаём игру один раз, когда компонент появился, и убираем, когда исчез
  useEffect(() => {
    const garden = createGarden(containerRef.current, {
      onCellClick: (cell) => onCellClickRef.current(cell),
    });
    gardenRef.current = garden;
    return () => {
      garden.destroy();
      gardenRef.current = null;
    };
  }, []);

  // Когда меняется список предметов или выбранный предмет, сообщаем игре
  useEffect(() => {
    if (gardenRef.current) gardenRef.current.setItems(items);
  }, [items]);

  useEffect(() => {
    if (gardenRef.current) gardenRef.current.setPlacing(placing);
  }, [placing]);

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', maxWidth: 720, aspectRatio: '1 / 1', margin: '0 auto' }}
    />
  );
}
