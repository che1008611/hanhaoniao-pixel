// 寒号鸟像素片：270×480 逻辑像素 ×4 → 1080×1920。
// 契约：一切画面是 T 的纯函数；禁 Math.random / Date.now / 跨帧状态；坐标取整到像素格。
// 全部画面代码自绘（无外部贴图素材）。
import { drawCaveScene, camAt, drawSubtitleScreen } from './scene_cave.js';

export const W = 270, H = 480, SCALE = 4;
export const DURATION = 12, LEAD = 0;
export const TOTAL = DURATION + LEAD;

// ———— 确定性数学 ————
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const seg = (t, a, b) => clamp((t - a) / (b - a || 1e-9));
export const TAU = Math.PI * 2;
export function hash1(n) {
  let x = Math.floor(n * 1000003) | 0;
  x = Math.imul(x ^ (x >>> 16), 0x7feb352d);
  x = Math.imul(x ^ (x >>> 15), 0x846ca68b);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}
export const hash2 = (a, b) => hash1(a * 374761.393 + b * 668265.263);
export const step = (t, fps = 15) => Math.floor(t * fps) / fps;
export const pulse = (t, c, w) => Math.exp(-(((t - c) / w) ** 2));

// 圆/拱的逐行跨度（保持像素硬边）
export function discRows(r) {
  const rows = [];
  for (let dy = -r; dy <= r; dy++) {
    const w = Math.floor(Math.sqrt(r * r - dy * dy) + 0.5);
    rows.push([dy, w]);
  }
  return rows;
}

// ———— 调色板 ————
export const PAL = {
  night0: '#0c1130', night1: '#1c2a58',
  star: '#e9edff', moon: '#ece7d4', moonCr: '#cfc8ae',
  rock: '#7d7290', rockDark: '#5b5270', rockLight: '#9b90a8', rockEdge: '#463e58',
  cave: '#161022', straw: '#c9a24a', strawDark: '#96742f',
  water: '#24406a', waterDeep: '#1a2f50', waterLight: '#3f6394', foam: '#dcebf9', foam2: '#a8c8e6',
  trunk: '#5c4832', trunkDark: '#443524', branch: '#6a543a',
  leafG: '#3d6b40', leafGl: '#5d8c4f', leafY: '#d6b24c', leafYd: '#a8883a',
  nest: '#d9a441', nestDark: '#a3762a', nestHi: '#f0c766',
  catStalk: '#6f7a3a', catHead: '#6b4a2c',
  zzz: '#cfc8ea',
  birdBody: '#8a6a4e', birdDark: '#6e523a', birdBelly: '#c8ab8a', birdInk: '#2e2118',
  magBlack: '#22242e', magWhite: '#e8e6e0', magBeak: '#d99a3a',
  fish: '#7a94b8', fire: '#ffe58a',
};

// ———— 像素字体 ————
let fontLoaded = false;
export async function loadFont() {
  if (fontLoaded) return;
  const f = new FontFace('fpix', "url(assets/fusion-pixel-12px-proportional-zh_hans.otf.woff2)");
  await f.load();
  document.fonts.add(f);
  fontLoaded = true;
}
export function text(g, s, x, y, o = {}) {
  const { px = 12, color = PAL.foam, align = 'left', outline = null, alpha = 1 } = o;
  const k = px / 12;
  if (!Number.isInteger(k) || k < 1) throw new Error('text px must be multiple of 12, got ' + px);
  g.save();
  g.imageSmoothingEnabled = false;
  g.font = '12px fpix';
  g.textBaseline = 'alphabetic';
  const w = g.measureText(s).width * k;
  let ox = x;
  if (align === 'center') ox = x - w / 2;
  else if (align === 'right') ox = x - w;
  ox = Math.round(ox); y = Math.round(y);
  const draw = (dx, dy, col) => {
    g.save(); g.translate(dx, dy); g.scale(k, k); g.fillStyle = col; g.fillText(s, 0, 0); g.restore();
  };
  if (outline) for (const [dx, dy] of [[k, 0], [-k, 0], [0, k], [0, -k], [k, k], [-k, k], [k, -k], [-k, -k]]) draw(ox + dx, y + dy, outline);
  g.globalAlpha *= alpha;
  draw(ox, y, color);
  g.restore();
}

// ———— 画布与镜头 ————
let buf, bctx, screen, sctx;
function setup() {
  buf = document.createElement('canvas'); buf.width = W; buf.height = H;
  bctx = buf.getContext('2d');
  screen = document.getElementById('screen');
  sctx = screen.getContext('2d');
}
export function renderAt(T, o = {}) {
  if (!bctx) setup();
  const t = T % TOTAL;
  bctx.clearRect(0, 0, W, H);
  drawCaveScene(bctx, t, PAL);
  // 镜头：源矩形取整，保持像素格
  const cam = camAt(t);
  const sw = Math.max(64, Math.round(W / cam.zoom));
  const sh = Math.round(sw * H / W);
  const sx = clamp(Math.round(cam.cx - sw / 2), 0, W - sw);
  const sy = clamp(Math.round(cam.cy - sh / 2), 0, H - sh);
  sctx.imageSmoothingEnabled = false;
  sctx.clearRect(0, 0, screen.width, screen.height);
  sctx.drawImage(buf, sx, sy, sw, sh, 0, 0, screen.width, screen.height);
  drawSubtitleScreen(sctx, t);
}
