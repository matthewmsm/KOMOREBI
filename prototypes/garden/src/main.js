import './style.css';
import Phaser from 'phaser';

const CELL = 128;  // размер клетки в игре, в пикселях
const COLS = 10;
const ROWS = 10;

// Предметы, которые стоят в саду (потом эти данные придут с сервера)
const testItems = [
  { item: 'sprout', x: 2, y: 3 },
  { item: 'sprout', x: 5, y: 5 },
];

class GardenScene extends Phaser.Scene {
  constructor() {
    super('garden');
    this.items = [];
    this.layer = null;
  }

  preload() {
    this.load.image('sprout', '/sprites/plant_sprout.png');
    this.load.image('grass', '/sprites/tile_grass.png');
  }

  create() {
    this.drawGrid();
    this.layer = this.add.container(0, 0);
    this.renderGarden(testItems);

    // клик по клетке: поставить заглушку
    this.input.on('pointerdown', (pointer) => {
      const x = Math.floor(pointer.worldX / CELL);
      const y = Math.floor(pointer.worldY / CELL);
      if (x < 0 || y < 0 || x >= COLS || y >= ROWS) return;
      if (this.isOccupied(x, y)) return;
      this.renderGarden([...this.items, { item: 'sprout', x, y }]);
    });
  }

    drawGrid() {
    this.add.tileSprite(0, 0, COLS * CELL, ROWS * CELL, 'grass')
      .setOrigin(0, 0)
      .setTileScale(0.5, 0.5);
    const g = this.add.graphics();
    g.lineStyle(2, 0xffffff, 0.25);
    for (let i = 0; i <= COLS; i++) g.lineBetween(i * CELL, 0, i * CELL, ROWS * CELL);
    for (let j = 0; j <= ROWS; j++) g.lineBetween(0, j * CELL, COLS * CELL, j * CELL);
  }

  isOccupied(x, y) {
    return this.items.some((it) => it.x === x && it.y === y);
  }

  // Рисует сад по списку предметов. Позже сюда придут данные с сервера.
 renderGarden(items) {
    this.layer.removeAll(true);
    this.items = items;
    items.forEach((it) => {
      const cx = it.x * CELL + CELL / 2;
      const cy = it.y * CELL + CELL / 2;
      const img = this.add.image(cx, cy, it.item).setDisplaySize(CELL, CELL);
      this.layer.add(img);
    });
  }

}

new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'app',
  width: COLS * CELL,
  height: ROWS * CELL,
  backgroundColor: '#dff3d8',
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  scene: GardenScene,
});
