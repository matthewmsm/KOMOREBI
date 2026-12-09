import { useEffect, useRef } from 'react';
import { createGarden } from './gardenGame';

export default function GardenCanvas({
  items,
  placing,
  movingItem,
  onCellClick,
  onItemHover,
  onCancelAction,
}) {
  const containerRef = useRef(null);
  const gardenRef = useRef(null);

  const onCellClickRef = useRef(onCellClick);
  onCellClickRef.current = onCellClick;

  const onItemHoverRef = useRef(onItemHover);
  onItemHoverRef.current = onItemHover;

  const onCancelActionRef = useRef(onCancelAction);
  onCancelActionRef.current = onCancelAction;

  useEffect(() => {
    const garden = createGarden(containerRef.current, {
      onCellClick: (cell) => onCellClickRef.current?.(cell),
      onItemHover: (item) => onItemHoverRef.current?.(item ?? null),
    });
    gardenRef.current = garden;

    if (items) garden.setItems(items);
    if (placing) garden.setPlacing(placing);
    if (movingItem) garden.setMovingItem?.(movingItem);

    function handleKeyDown(e) {
      if (e.key === 'Escape') {
        onCancelActionRef.current?.();
      }
    }
    window.addEventListener('keydown', handleKeyDown);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      garden.destroy();
      gardenRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (gardenRef.current) gardenRef.current.setItems(items);
  }, [items]);

  useEffect(() => {
    if (gardenRef.current) gardenRef.current.setPlacing(placing);
  }, [placing]);

  useEffect(() => {
    if (gardenRef.current) gardenRef.current.setMovingItem?.(movingItem ?? null);
  }, [movingItem]);

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', maxWidth: 720, aspectRatio: '1 / 1', margin: '0 auto' }}
    />
  );
}
