import Phaser from 'phaser';
import { SPRITES, GRASS } from './assets';

export const CELL = 128; // размер клетки в игре, в пикселях
export const COLS = 10;
export const ROWS = 10;

class GardenScene extends Phaser.Scene {
  constructor(callbacks) {
    super('garden');
    this.callbacks = callbacks;
    this.ready = false;
    this.rendered = false;
    this.items = [];          // предметы, которые сейчас нарисованы
    this.pendingItems = null; // предметы, пришедшие до того, как сцена готова
    this.placing = null;      // ключ выбранного в магазине предмета или null
    this.ghost = null;        // полупрозрачный предмет под курсором
  }

  preload() {
    this.load.image('grass', `/sprites/${GRASS}`);
    Object.entries(SPRITES).forEach(([key, file]) => {
      this.load.image(key, `/sprites/${file}`);
    });
  }

  create() {
    this.drawGround();
    this.hover = this.add.rectangle(0, 0, CELL, CELL, 0xffffff, 0.25).setOrigin(0, 0).setVisible(false);
    this.layer = this.add.container(0, 0);

    this.input.on('pointermove', (pointer) => this.updateHover(pointer));
    this.input.on('gameout', () => this.hideHover());
    this.input.on('pointerdown', (pointer) => {
      const cell = this.cellAt(pointer);
      if (!cell) return;
      this.callbacks.onCellClick({ ...cell, occupied: this.isOccupied(cell.x, cell.y) });
    });

    this.ready = true;
    this.setPlacing(this.placing);
    if (this.pendingItems) this.renderGarden(this.pendingItems);
  }

  // ---------- Земля ----------

  drawGround() {
    if (this.textures.exists('grass')) {
      const scale = CELL / this.textures.get('grass').getSourceImage().width;
      this.add
        .tileSprite(0, 0, COLS * CELL, ROWS * CELL, 'grass')
        .setOrigin(0, 0)
        .setTileScale(scale, scale);
    } else {
      // картинки травы ещё нет: заливаем поле зелёным
      this.add.rectangle(0, 0, COLS * CELL, ROWS * CELL, 0xa8d5a2).setOrigin(0, 0);
    }
    const g = this.add.graphics();
    g.lineStyle(2, 0xffffff, 0.15);
    for (let i = 0; i <= COLS; i++) g.lineBetween(i * CELL, 0, i * CELL, ROWS * CELL);
    for (let j = 0; j <= ROWS; j++) g.lineBetween(0, j * CELL, COLS * CELL, j * CELL);
  }

  // ---------- Клетки ----------

  cellAt(pointer) {
    const x = Math.floor(pointer.worldX / CELL);
    const y = Math.floor(pointer.worldY / CELL);
    if (x < 0 || y < 0 || x >= COLS || y >= ROWS) return null;
    return { x, y };
  }

  isOccupied(x, y) {
    return this.items.some((it) => it.x === x && it.y === y);
  }

  // ---------- Курсор и предмет-призрак ----------

  updateHover(pointer) {
    const cell = this.cellAt(pointer);
    if (!cell) {
      this.hideHover();
      return;
    }
    const occupied = this.isOccupied(cell.x, cell.y);
    this.hover
      .setPosition(cell.x * CELL, cell.y * CELL)
      .setFillStyle(occupied ? 0x888888 : 0xffffff, occupied ? 0.35 : 0.25)
      .setVisible(true);
    if (this.ghost) {
      this.ghost
        .setPosition(cell.x * CELL + CELL / 2, cell.y * CELL + CELL / 2)
        .setVisible(!occupied);
    }
  }

  hideHover() {
    this.hover.setVisible(false);
    if (this.ghost) this.ghost.setVisible(false);
  }

  // React вызывает, когда пользователь выбрал предмет в магазине (или отменил выбор)
  setPlacing(key) {
    this.placing = key;
    if (!this.ready) return;
    if (this.ghost) {
      this.ghost.destroy();
      this.ghost = null;
    }
    if (key) {
      this.ghost = this.makeItemObject(key, 0, 0).setAlpha(0.5).setVisible(false);
    }
  }

  // ---------- Предметы ----------

  // Картинка предмета с учётом стадии роста (0/1/2) или заглушка, если текстуры нет
  makeItemObject(key, cx, cy, stage = 2) {
    if (this.textures.exists(key)) {
      const img = this.add.image(cx, cy, key).setDisplaySize(CELL, CELL);
      const stageScale = stage === 0 ? 0.65 : stage === 1 ? 0.82 : 1.0;
      img.setScale(img.scaleX * stageScale, img.scaleY * stageScale);
      return img;
    }
    return this.add.rectangle(cx, cy, CELL * 0.6, CELL * 0.6, 0xe8a33d);
  }

  // React вызывает, когда пришёл новый список предметов
  setItems(items) {
    if (!this.ready) {
      this.pendingItems = items;
      return;
    }
    this.renderGarden(items);
  }


  // React вызывает, когда пришёл новый список предметов
  setItems(items) {
    if (!this.ready) {
      this.pendingItems = items;
      return;
    }
    this.renderGarden(items);
  }

  // Рисует сад по списку предметов; новые предметы появляются с анимацией
  renderGarden(items) {
    const known = new Set(this.items.map((it) => it.id));
    const firstRender = !this.rendered;
    this.layer.removeAll(true);
    this.items = items;
    this.rendered = true;
    items.forEach((it) => {
      const stage = it.stage ?? 2;
      const obj = this.makeItemObject(
        it.item,
        it.x * CELL + CELL / 2,
        it.y * CELL + CELL / 2,
        stage
      );
      this.layer.add(obj);
      if (!firstRender && !known.has(it.id)) this.playAppear(obj);
    });
  }

  playAppear(obj) {
    const targetX = obj.scaleX;
    const targetY = obj.scaleY;
    obj.setScale(0, 0);
    this.tweens.add({
      targets: obj,
      scaleX: targetX,
      scaleY: targetY,
      duration: 350,
      ease: 'Back.Out',
    });
  }
}

// Создаёт игру внутри элемента parent. Возвращает «пульт» для React.
export function createGarden(parent, { onCellClick }) {
  const scene = new GardenScene({ onCellClick });
  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent,
    width: COLS * CELL,
    height: ROWS * CELL,
    backgroundColor: '#dff3d8',
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    scene,
  });
  return {
    setItems: (items) => scene.setItems(items),
    setPlacing: (key) => scene.setPlacing(key),
    destroy: () => game.destroy(true),
  };
}


