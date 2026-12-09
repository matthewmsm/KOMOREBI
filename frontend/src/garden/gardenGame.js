import Phaser from 'phaser';
import { SPRITES, GRASS } from './assets';

export const CELL = 128;
export const COLS = 10;
export const ROWS = 10;

class GardenScene extends Phaser.Scene {
  constructor(callbacks) {
    super('garden');
    this.callbacks = callbacks;
    this.ready = false;
    this.rendered = false;
    this.items = [];
    this.pendingItems = null;
    this.placing = null;
    this.movingItem = null;
    this.ghost = null;
    this.selectionBox = null;
    this.itemObjects = new Map();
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
    this.selectionBox = this.add
      .rectangle(0, 0, CELL - 8, CELL - 8)
      .setOrigin(0, 0)
      .setStrokeStyle(4, 0x2e7d32, 0.95)
      .setVisible(false);

    this.input.on('pointermove', (pointer) => this.updateHover(pointer));
    this.input.on('gameout', () => this.hideHover());
    this.input.on('pointerdown', (pointer) => {
      const cell = this.cellAt(pointer);
      if (!cell) return;
      const item = this.itemAt(cell.x, cell.y);
      this.callbacks.onCellClick({
        ...cell,
        occupied: Boolean(item),
        item: item || null,
      });
    });

    this.ready = true;
    this.setPlacing(this.placing);
    this.setMovingItem(this.movingItem);
    if (this.pendingItems) this.renderGarden(this.pendingItems);
  }

  drawGround() {
    if (this.textures.exists('grass')) {
      const scale = CELL / this.textures.get('grass').getSourceImage().width;
      this.add
        .tileSprite(0, 0, COLS * CELL, ROWS * CELL, 'grass')
        .setOrigin(0, 0)
        .setTileScale(scale, scale);
    } else {
      this.add.rectangle(0, 0, COLS * CELL, ROWS * CELL, 0xa8d5a2).setOrigin(0, 0);
    }
    const g = this.add.graphics();
    g.lineStyle(2, 0xffffff, 0.15);
    for (let i = 0; i <= COLS; i++) g.lineBetween(i * CELL, 0, i * CELL, ROWS * CELL);
    for (let j = 0; j <= ROWS; j++) g.lineBetween(0, j * CELL, COLS * CELL, j * CELL);
  }

  cellAt(pointer) {
    const x = Math.floor(pointer.worldX / CELL);
    const y = Math.floor(pointer.worldY / CELL);
    if (x < 0 || y < 0 || x >= COLS || y >= ROWS) return null;
    return { x, y };
  }

  itemAt(x, y) {
    return this.items.find((it) => it.x === x && it.y === y) || null;
  }

  isOccupied(x, y) {
    return Boolean(this.itemAt(x, y));
  }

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
    const item = this.itemAt(cell.x, cell.y);
    this.callbacks.onItemHover?.(item || null);
  }

  hideHover() {
    this.hover.setVisible(false);
    if (this.ghost) this.ghost.setVisible(false);
    this.callbacks.onItemHover?.(null);
  }

  syncGhost() {
    if (!this.ready) return;
    if (this.ghost) {
      this.ghost.destroy();
      this.ghost = null;
    }
    const previewKey = this.placing || this.movingItem?.item || null;
    if (previewKey) {
      this.ghost = this.makeItemObject(previewKey, 0, 0, this.movingItem?.stage ?? 2)
        .setAlpha(0.5)
        .setVisible(false);
    }
  }

  syncSelectionBox() {
    if (!this.ready || !this.selectionBox) return;

    // Сначала возвращаем 100% яркость всем объектам на слое сада
    if (this.layer) {
      this.layer.each((child) => {
        if (typeof child.setAlpha === 'function') {
          child.setAlpha(1);
        }
      });
    }

    if (!this.movingItem) {
      this.selectionBox.setVisible(false);
      return;
    }

    const current =
      this.items.find((it) => it.id === this.movingItem.id) || this.movingItem;
    const movingObj = this.itemObjects.get(current.id);
    if (movingObj && typeof movingObj.setAlpha === 'function') {
      movingObj.setAlpha(0.65);
    }

    this.selectionBox
      .setPosition(current.x * CELL + 4, current.y * CELL + 4)
      .setVisible(true);
  }

  setPlacing(key) {
    this.placing = key || null;
    this.syncGhost();
  }

  setMovingItem(item) {
    this.movingItem = item || null;
    this.syncSelectionBox();
    this.syncGhost();
  }

  makeItemObject(key, cx, cy, stage = 2) {
    if (this.textures.exists(key)) {
      const img = this.add.image(cx, cy, key).setDisplaySize(CELL, CELL);
      const stageScale = stage === 0 ? 0.65 : stage === 1 ? 0.82 : 1.0;
      img.setScale(img.scaleX * stageScale, img.scaleY * stageScale);
      return img;
    }
    return this.add.rectangle(cx, cy, CELL * 0.6, CELL * 0.6, 0xe8a33d);
  }

  setItems(items) {
    if (!this.ready) {
      this.pendingItems = items;
      return;
    }
    this.renderGarden(items);
  }

  renderGarden(items) {
    const known = new Set(this.items.map((it) => it.id));
    const firstRender = !this.rendered;
    this.layer.removeAll(true);
    this.itemObjects.clear();
    this.items = items;
    this.rendered = true;

    items.forEach((it) => {
      const stage = it.stage ?? 2;
      const isBeingMoved = this.movingItem && this.movingItem.id === it.id;
      const obj = this.makeItemObject(
        it.item,
        it.x * CELL + CELL / 2,
        it.y * CELL + CELL / 2,
        stage
      );
      obj.setAlpha(isBeingMoved ? 0.65 : 1);
      this.layer.add(obj);
      if (it.id !== undefined && it.id !== null) {
        this.itemObjects.set(it.id, obj);
      }
      if (!firstRender && !known.has(it.id)) this.playAppear(obj);
    });

    this.syncSelectionBox();
  }

  playAppear(obj) {
    const targetX = obj.scaleX;
    const targetY = obj.scaleY;
    obj.setScale(0, 0);
    this.tweens.add({
      targets: obj,
      scaleX: targetX,
      scaleY: targetY,
      duration: 50,
      ease: 'Quad.Out',
    });
  }
}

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
    setMovingItem: (item) => scene.setMovingItem(item),
    destroy: () => game.destroy(true),
  };
}
