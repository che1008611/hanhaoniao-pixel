// 场景一：《寒号鸟在山里山洞》—— 夜。全画面代码自绘像素。
// 构图：左灰紫石崖、崖底左下拱洞（寒号鸟蜷窝睡觉）、崖缝河流沿跌水台泻入水潭、
// 右侧大杨树金篮窝、喜鹊飞回、夜空光线+流星+萤火虫、黄叶飘落、鱼跃、底部课文旁白。
import { PAL, hash2, seg, step, discRows, text, TAU, pulse } from './engine.js';

function rect(g, x, y, w, h, c, a = 1) {
  if (a <= 0) return;
  g.globalAlpha = a; g.fillStyle = c;
  g.fillRect(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
  g.globalAlpha = 1;
}
function disc(g, cx, cy, r, c, a = 1) {
  for (const [dy, w] of discRows(r)) rect(g, cx - w, cy + dy, w * 2 + 1, 1, c, a);
}
function ellip(g, cx, cy, rx, ry, c, a = 1) {
  for (let dy = -ry; dy <= ry; dy++) {
    const w = Math.floor(rx * Math.sqrt(Math.max(0, 1 - (dy / ry) ** 2)) + 0.5);
    if (w > 0) rect(g, cx - w, cy + dy, w * 2 + 1, 1, c, a);
  }
}
function mix(c0, c1, t) {
  const p = (c) => [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)];
  const [r0, g0, b0] = p(c0), [r1, g1, b1] = p(c1);
  return `rgb(${Math.round(r0 + (r1 - r0) * t)},${Math.round(g0 + (g1 - g0) * t)},${Math.round(b0 + (b1 - b0) * t)})`;
}
function polyRows(g, pts, yTop, yBot, c, xLeft = 0) {
  g.fillStyle = c;
  const lastX = pts[pts.length - 1][0];
  for (let y = Math.ceil(yTop); y <= yBot; y++) {
    let xr = y > pts[pts.length - 1][1] ? lastX : xLeft;
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
      if (y >= Math.min(y0, y1) && y <= Math.max(y0, y1) && y0 !== y1) {
        const t = (y - y0) / (y1 - y0);
        xr = Math.max(xr, x0 + (x1 - x0) * t);
      } else if (y0 === y1 && y === y0) xr = Math.max(xr, Math.max(x0, x1));
    }
    g.fillRect(xLeft, y, Math.round(xr) - xLeft, 1);
  }
}

// ———— 天空：渐变+光楔+星+流星+云絮+月 ————
function sky(g, T) {
  const bands = 12;
  for (let i = 0; i < bands; i++) {
    g.fillStyle = mix(PAL.night0, PAL.night1, (i / (bands - 1)) ** 1.4);
    g.fillRect(0, Math.round((412 / bands) * i), 270, Math.ceil(412 / bands) + 1);
  }
  const mx = 150, my = 74;
  g.save();
  for (let i = 0; i < 12; i++) {
    const a0 = (i / 12) * TAU + T * 0.02;
    g.globalAlpha = 0.05 + 0.035 * Math.sin(T * 1.1 + i * 2.1);
    g.fillStyle = '#8fa8e0';
    g.beginPath();
    g.moveTo(mx, my);
    g.lineTo(mx + Math.cos(a0) * 240, my + Math.sin(a0) * 240);
    g.lineTo(mx + Math.cos(a0 + TAU / 24) * 240, my + Math.sin(a0 + TAU / 24) * 240);
    g.closePath(); g.fill();
  }
  g.restore(); g.globalAlpha = 1;
  for (let i = 0; i < 52; i++) {
    const x = Math.round(hash2(i, 1) * 268) + 1;
    const y = Math.round(hash2(i, 2) * 200) + 2;
    const tw = 0.35 + 0.65 * Math.abs(Math.sin(T * (0.7 + hash2(i, 3)) + i * 1.7));
    rect(g, x, y, 1, 1, PAL.star, tw * 0.9);
    if (hash2(i, 4) > 0.82) { rect(g, x - 1, y, 3, 1, PAL.star, tw * 0.5); rect(g, x, y - 1, 1, 3, PAL.star, tw * 0.5); }
  }
  // 流星：每 6.2s 一颗
  const su = (T % 6.2) / 1.1;
  if (su >= 0 && su < 1) {
    const sx0 = 40 + hash2(Math.floor(T / 6.2), 61) * 90, sy0 = 20 + hash2(Math.floor(T / 6.2), 62) * 40;
    const a = Math.sin(su * Math.PI);
    for (let k = 0; k < 9; k++) rect(g, sx0 + su * 90 - k * 3, sy0 + su * 34 - k * 1.1, 2, 1, PAL.star, a * (1 - k / 9) * 0.9);
  }
  // 云絮掠月（薄而淡）
  for (let i = 0; i < 2; i++) {
    const cx = ((T * (3 + i * 2) + i * 130) % 340) - 60;
    rect(g, cx, 58 + i * 22, 60 - i * 14, 2, '#39487f', 0.5);
    rect(g, cx + 12, 56 + i * 22, 30, 1, '#4a5a94', 0.4);
  }
  disc(g, mx, my, 16, PAL.moon, 0.10);
  disc(g, mx, my, 12, PAL.moon, 0.16);
  disc(g, mx, my, 7, PAL.moon, 1);
  rect(g, mx - 3, my - 2, 2, 2, PAL.moonCr); rect(g, mx + 1, my + 2, 2, 1, PAL.moonCr); rect(g, mx + 2, my - 4, 1, 1, PAL.moonCr);
}

// ———— 左石崖（含山洞） ————
const RIDGE = [[0, 146], [18, 136], [40, 140], [58, 130], [80, 137], [98, 148], [112, 160], [118, 170]];
function cliff(g, T) {
  polyRows(g, RIDGE, 126, 480, PAL.rock, 0);
  rect(g, 98, 178, 20, 302, PAL.rockDark);
  g.fillStyle = PAL.rockLight;
  for (let i = 0; i < RIDGE.length - 1; i++) {
    const [x0, y0] = RIDGE[i], [x1, y1] = RIDGE[i + 1];
    const n = Math.max(1, Math.round(Math.abs(x1 - x0)));
    for (let s = 0; s <= n; s++) {
      const x = Math.round(x0 + (x1 - x0) * (s / n));
      const y = Math.round(y0 + (y1 - y0) * (s / n));
      g.fillRect(x, y, x1 >= x0 ? 2 : 1, 2);
    }
  }
  for (let i = 0; i < 12; i++) {
    const y = 200 + i * 22, x = Math.round(hash2(i, 9) * 60);
    rect(g, x, y, 10 + hash2(i, 10) * 18, 1, PAL.rockDark, 0.7);
    if (i % 3 === 0) rect(g, x + 8, y + 4, 12 + hash2(i, 11) * 10, 1, PAL.rockEdge, 0.5);
  }
}

// ———— 水系：跌水台 + 瀑布 + 水潭 ————
function waterfall(g, T) {
  // 崖缝河流 → 岩台向右流 → 倾泻
  const ledgeY = 190;
  polyRows(g, [[104, ledgeY + 8], [118, ledgeY - 4], [142, ledgeY - 8], [166, ledgeY], [174, ledgeY + 12]], ledgeY - 10, ledgeY + 14, PAL.rock, 100);
  rect(g, 100, ledgeY + 8, 76, 6, PAL.rockDark);
  // 台面河流：水流 dashes 向右移动
  g.fillStyle = PAL.waterLight; g.fillRect(110, ledgeY + 2, 58, 5);
  for (let i = 0; i < 9; i++) {
    const x = 110 + ((i * 13 + T * 46) % 56);
    rect(g, x, ledgeY + 2 + (i % 3), 7, 1, PAL.foam2, 0.85);
    rect(g, x + 3, ledgeY + 4, 4, 1, PAL.foam, 0.6);
  }
  rect(g, 166, ledgeY, 4, 6, PAL.foam, 0.9); // 溢口白边
  // 瀑布主体：上窄下宽 + 行波 + 长条水纹
  const topW = 26, botW = 44, xC = 158, y0 = ledgeY + 7, y1 = 416;
  for (let y = y0; y < y1; y++) {
    const k = (y - y0) / (y1 - y0);
    const wHalf = Math.round((topW + (botW - topW) * k) / 2);
    const wob = Math.round(Math.sin(y * 0.09 + T * 2.2) * (0.4 + k * 1.2));
    g.fillStyle = mix('#3f6394', '#5d86b8', k);
    g.fillRect(xC - wHalf + wob, y, wHalf * 2, 1);
  }
  // 长条白色水纹（多列、错相位、越到底越散）
  for (let i = 0; i < 10; i++) {
    const colX = xC - 11 + i * 2.6;
    for (let y = y0 + 6; y < y1; y += 2) {
      const k = (y - y0) / (y1 - y0);
      const ph = (y * 1.9 + T * (150 + i * 7) + i * 31) % 37;
      if (ph < 15) {
        const len = 3 + k * 6;
        rect(g, colX + Math.sin(y * 0.09 + T * 2.2) * (0.4 + k * 1.2) + (hash2(i, Math.floor(y / 24)) - 0.5) * 2 * k, y, 1, len, i % 2 ? PAL.foam : PAL.foam2, (0.28 + 0.4 * (ph / 15)) * (0.5 + 0.5 * k));
        y += len - 1;
      }
    }
  }
  // 顶口倒挂白弧 + 两侧溅雾
  rect(g, xC - 13, y0, 26, 2, PAL.foam, 0.95);
  rect(g, xC - 15, y0 + 2, 3, 8, PAL.foam2, 0.5 + 0.2 * Math.sin(T * 7));
  rect(g, xC + 12, y0 + 2, 3, 8, PAL.foam2, 0.5 + 0.2 * Math.sin(T * 7 + 2));
  // 落水点：横向泡沫排 + 溅起水滴
  rect(g, xC - 20, 404, 40, 3, PAL.foam, 0.95);
  rect(g, xC - 26, 407, 52, 3, PAL.foam2, 0.7 + 0.15 * Math.sin(T * 9));
  rect(g, xC - 16, 410, 32, 2, PAL.foam, 0.5);
  for (let k = 0; k < 7; k++) {
    const tk = (T * 1.6 + k * 0.19) % 1;
    const px = xC + (k - 3) * 9 + Math.sin(tk * TAU + k) * 3;
    const py = 401 - 22 * 4 * tk * (1 - tk);
    rect(g, px, py, 2, 2, PAL.foam, tk < 0.12 || tk > 0.85 ? 0.4 : 0.95);
  }
  // 升腾水雾
  for (let i = 0; i < 4; i++) {
    const u = ((T * 0.5 + i * 0.27) % 1);
    const my = 402 - u * 60, a = (1 - u) * 0.16 * (u > 0.05 ? 1 : u / 0.05);
    rect(g, xC - 18 + Math.sin(T * 1.2 + i * 2.4) * 8 + i * 9, my, 10, 3, PAL.foam2, a);
    rect(g, xC - 14 + Math.sin(T * 1.2 + i * 2.4) * 8 + i * 9, my - 3, 5, 2, PAL.foam2, a * 0.8);
  }
}
function pool(g, T) {
  rect(g, 106, 412, 164, 68, PAL.waterDeep);
  rect(g, 106, 412, 164, 5, PAL.water);
  // 涟漪：瀑布主圈 + 随机雨点圈
  for (let k = 0; k < 4; k++) {
    const ph = (T * 0.9 + k * 0.27) % 1;
    const r = 6 + ph * 32, a = (1 - ph) * 0.5;
    rect(g, 158 - r, 418, r * 2, 1, PAL.foam2, a);
    rect(g, 158 - r * 0.75, 415, r * 1.5, 1, PAL.foam2, a * 0.6);
    rect(g, 158 - r * 0.75, 421, r * 1.5, 1, PAL.foam2, a * 0.6);
  }
  for (let k = 0; k < 3; k++) {
    const gid = Math.floor(T * 0.8) * 3 + k;
    const ph = (T * 0.8 * 1.25 + gid * 0.37) % 1;
    const rx0 = 116 + hash2(gid, 71) * 140;
    const r = 2 + ph * 7, a = (1 - ph) * 0.35;
    rect(g, rx0 - r, 428 + hash2(gid, 72) * 40, r * 2, 1, PAL.foam2, a);
  }
  // 碎光漂移 + 月光倒影晃动
  for (let j = 0; j < 12; j++) {
    const y = 422 + j * 5;
    const sp = 10 + hash2(j, 31) * 16;
    const x = 112 + ((hash2(j, 32) * 160 + T * sp) % 150);
    rect(g, x, y, 7 + hash2(j, 33) * 10, 1, PAL.waterLight, 0.35);
  }
  for (let j = 0; j < 4; j++) {
    const wob = Math.round(Math.sin(T * 2.2 + j * 1.4) * 2);
    rect(g, 152 + wob, 430 + j * 4, 12 - j * 2, 1, PAL.moon, 0.3 - j * 0.06);
  }
  // 鱼跃：每 7s 一次
  const u = ((T - 2.2) % 7) / 0.9;
  if (u >= 0 && u < 1) {
    const fx = 205 - u * 10, fy = 430 - Math.sin(u * Math.PI) * 34;
    const dir = Math.sin(u * Math.PI);
    rect(g, fx - 3, fy, 7, 2, PAL.fish);
    rect(g, fx - 5, fy + (dir > 0.7 ? -1 : dir < 0.3 ? 1 : 0), 3, 2, PAL.fish, 0.9);
    rect(g, fx + 4, fy - 1, 1, 1, PAL.fish, 0.8);
    if (u < 0.15 || u > 0.85) {
      rect(g, fx - 4, 428, 9, 2, PAL.foam, 0.8);
      rect(g, fx - 1, fy + (u < 0.15 ? 6 : -6), 2, 2, PAL.foam, 0.7);
    }
  }
  rect(g, 102, 412, 6, 68, PAL.rockDark);
  rect(g, 98, 418, 6, 62, PAL.rockEdge);
}
function mist(g, T) {
  rect(g, 120 + Math.sin(T * 0.5) * 8, 396, 90, 3, PAL.foam2, 0.10 + 0.04 * Math.sin(T * 0.8));
}

// ———— 右侧杨树 + 篮窝 + 喜鹊（代码自绘） ————
function canopy(g, T) {
  const ell = [[242, 142, 80, 64], [200, 112, 46, 38], [256, 192, 44, 34]];
  for (let cy = 78; cy < 232; cy += 6) {
    for (let cx = 166; cx < 270; cx += 6) {
      let inside = false;
      for (const [ex, ey, rx, ry] of ell) {
        const dx = (cx - ex) / rx, dy = (cy - ey) / ry;
        if (dx * dx + dy * dy <= 1) { inside = true; break; }
      }
      if (!inside) continue;
      const h = hash2(cx, cy);
      let c = PAL.leafG;
      if (h > 0.84) c = PAL.leafGl;
      if (h < 0.08 + 0.06 * ((cx - 166) / 104)) c = PAL.leafY;
      g.fillStyle = c; g.fillRect(cx, cy, 6, 6);
      if (hash2(cx + 3, cy + 3) > 0.7) { g.fillStyle = PAL.leafYd; g.fillRect(cx + 2, cy + 3, 2, 2); }
    }
  }
  // 冠层随风涌动的高光边
  for (let i = 0; i < 5; i++) {
    const y = 100 + i * 24;
    const x = 172 + Math.sin(T * 1.4 + i) * 6;
    rect(g, x, y, 16, 1, PAL.leafGl, 0.5);
  }
}
function poplar(g, T) {
  rect(g, 226, 130, 16, 350, PAL.trunk);
  rect(g, 236, 130, 6, 350, PAL.trunkDark);
  rect(g, 224, 130, 3, 350, PAL.rockEdge, 0.35);
  for (let i = 0; i < 5; i++) rect(g, 228, 160 + i * 62, 5, 2, PAL.trunkDark);
  rect(g, 220, 470, 28, 10, PAL.trunk); rect(g, 216, 476, 36, 4, PAL.trunkDark);
  rect(g, 182, 208, 46, 5, PAL.branch);
  rect(g, 182, 206, 30, 2, PAL.trunk, 0.7);
  canopy(g, T);
  // 金篮窝
  const nx = 186, ny = 192;
  rect(g, nx, ny + 6, 30, 3, PAL.nest);
  rect(g, nx + 1, ny + 9, 28, 4, PAL.nestDark);
  rect(g, nx + 3, ny + 4, 24, 3, PAL.nestHi);
  rect(g, nx + 4, ny + 8, 22, 2, PAL.nest);
  for (let i = 0; i < 6; i++) rect(g, nx + 3 + i * 4, ny + 5 + (i % 2), 3, 1, PAL.nestDark, 0.9);
  // 窝里两枚蛋尖偶尔露头（窝的生气）
  const peek = Math.sin(T * 0.9) > 0.86 ? 1 : 0;
  if (peek) { rect(g, nx + 10, ny + 3, 3, 2, PAL.foam); rect(g, nx + 15, ny + 3, 3, 2, PAL.foam); }
}
function magpie(g, T) {
  const P = 7;
  const u = (T % P) / P;
  let x, y, alpha = 1;
  if (u < 0.62) {
    const k = seg(u, 0, 0.62), e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
    x = 272 - e * 66; y = 128 + e * 62 + Math.sin(e * TAU) * 6;
  } else if (u < 0.72) {
    x = 206 + Math.sin(T * 14) * 1; y = 186 + Math.sin(T * 11) * 1.5;
  } else {
    const k = seg(u, 0.72, 1);
    x = 206 - k * 90; y = 190 + k * 40;
    alpha = 1 - seg(k, 0.75, 1);
  }
  drawMagpie(g, x, y, T, alpha);
  if (u < 0.72) rect(g, x - 14, y + 2, 6, 2, PAL.straw);
  const dropK = seg(u, 0.62, 0.72);
  if (dropK > 0 && dropK < 1) rect(g, 198, 176 + dropK * 18, 5, 2, PAL.straw);
}
// 代码自绘喜鹊（约 22×14，朝左飞，扑翅 3 帧）
function drawMagpie(g, x, y, T, alpha = 1) {
  const flap = Math.floor(step(T, 15)) % 3;      // 0 上 1 中 2 下
  g.globalAlpha = alpha;
  const bx = Math.round(x), by = Math.round(y);
  // 长尾（右后）
  rect(g, bx + 6, by - 1, 10, 2, PAL.magBlack);
  rect(g, bx + 14, by - 2, 4, 1, PAL.magBlack, 0.9);
  // 身体
  ellip(g, bx, by, 7, 4, PAL.magWhite);
  rect(g, bx - 5, by - 4, 12, 3, PAL.magBlack);   // 背
  ellip(g, bx - 5, by - 3, 4, 3, PAL.magBlack);   // 头
  rect(g, bx - 10, by - 3, 4, 2, PAL.magBeak);    // 喙
  rect(g, bx - 6, by - 3, 1, 1, PAL.foam);        // 眼
  rect(g, bx - 2, by + 1, 4, 3, PAL.magBlack);    // 胸前黑
  // 翅膀 3 帧
  if (flap === 0) {
    for (let i = 0; i < 5; i++) rect(g, bx - 3 + i, by - 6 - i * 2, 9 - i, 2, PAL.magBlack);
  } else if (flap === 1) {
    for (let i = 0; i < 5; i++) rect(g, bx - 2 + i, by - 4 + i, 9 - i, 2, PAL.magBlack);
  } else {
    for (let i = 0; i < 5; i++) rect(g, bx - 1 + i, by + 2 + i, 9 - i, 2, PAL.magBlack);
  }
  g.globalAlpha = 1;
}

// ———— 山洞与寒号鸟（代码自绘，蜷睡+发抖+Z） ————
function cave(g, T) {
  const cx = 55, cy = 462, rx = 41, ryTop = 404;
  for (let y = ryTop; y <= 480; y++) {
    const k = (y - cy) / (cy - ryTop);
    const w = Math.round(rx * Math.sqrt(Math.min(1, k)));
    rect(g, cx - w, y, w * 2 + 1, 1, PAL.cave);
    rect(g, cx - w - 2, y, 2, 1, PAL.rockEdge);
    rect(g, cx + w + 1, y, 2, 1, PAL.rockEdge);
  }
  for (let i = 0; i < 26; i++) {
    const side = i % 2;
    const x = side ? 16 + Math.round(hash2(i, 21) * 12) : 76 + Math.round(hash2(i, 22) * 12);
    const y = 468 + Math.round(hash2(i, 23) * 8);
    if (y > 479) continue;
    rect(g, x, y, 3 + hash2(i, 24) * 3, 1, hash2(i, 25) > 0.5 ? PAL.straw : PAL.strawDark, 0.85);
  }
}
function hanhaoniao(g, T) {
  // 蜷睡的寒号鸟（鼯鼠，约 42×30）：呼吸 2 帧 + 周期性发抖 + 耳朵抽动 + 闭眼
  const shiver = (T % 4.5) < 0.6 ? Math.round(Math.sin(T * 40)) : 0;
  const f = Math.floor(step(T, 2.5)) % 2;
  const bx = 20 + shiver, by = 424 + f;
  // 枯草窝
  ellip(g, 42, 460, 22, 6, PAL.strawDark);
  ellip(g, 42, 458, 20, 5, PAL.straw, 0.9);
  for (let i = 0; i < 8; i++) rect(g, 26 + i * 4, 452 + (i % 3), 3, 1, PAL.strawDark, 0.85);
  // 滑翔膜翅（包住身体的后侧）
  ellip(g, bx + 22, by + 14, 17, 10, PAL.birdDark);
  ellip(g, bx + 20, by + 13, 15, 8, PAL.birdBody);
  for (let i = 0; i < 3; i++) rect(g, bx + 10 + i * 7, by + 7, 2, 12, PAL.birdDark, 0.45);
  // 尾巴绕到身前
  ellip(g, bx + 6, by + 22, 9, 5, PAL.birdDark);
  rect(g, bx - 1, by + 21, 12, 1, PAL.birdBody, 0.75);
  // 身体与肚子
  ellip(g, bx + 14, by + 12, 12, 9, PAL.birdBody);
  ellip(g, bx + 10, by + 14, 7, 5, PAL.birdBelly);
  // 头（朝左）+ 吻 + 闭眼 + 耳簇
  ellip(g, bx + 1, by + 4, 7, 6, PAL.birdBody);
  rect(g, bx - 6, by + 4, 7, 3, PAL.birdBody);
  rect(g, bx - 8, by + 5, 3, 2, PAL.birdDark);
  rect(g, bx + 1, by + 4, 3, 1, PAL.birdInk);
  const tw = Math.sin(T * 3.1) > 0.92 ? -1 : 0;
  rect(g, bx - 2, by - 4 + tw, 3, 5, PAL.birdDark);
  rect(g, bx + 4, by - 5 + tw, 3, 6, PAL.birdDark);
  // Z z z（标准像素 Z）
  const ZROWS = [1,1,1,1,1, 0,0,0,1,0, 0,0,1,0,0, 0,1,0,0,0, 1,1,1,1,1];
  for (let k = 0; k < 3; k++) {
    const tk = ((T * 1.8 - k * 0.62) % 1.8) / 1.8;
    if (tk < 0 || tk > 1) continue;
    const a = tk < 0.15 ? tk / 0.15 : 1 - seg(tk, 0.7, 1);
    const x = 62 + 9 * tk + 2 * Math.sin(tk * TAU), y = 398 - 20 * tk;
    const s = 1 + Math.round(tk * 1.5);
    for (let r = 0; r < 5; r++) for (let c = 0; c < 5; c++) {
      if (ZROWS[r * 5 + c]) rect(g, x + c * s, y + r * s, s, s, PAL.zzz, a * 0.95);
    }
  }
}

// ———— 环境动效：落叶/萤火虫/香蒲/远鸟 ————
function leaves(g, T) {
  for (let i = 0; i < 9; i++) {
    const p = 3.4 + hash2(i, 41) * 2.6;
    const u = (T / p + hash2(i, 42)) % 1;
    const x0 = 150 + hash2(i, 43) * 112;
    const x = x0 + Math.sin(u * TAU * 2 + i * 2.2) * (10 + hash2(i, 44) * 9);
    const y = 110 + u * 310;
    if (y > 466) continue;
    const fl = Math.floor(T * 7 + i) % 2;
    rect(g, x, y, 3, 2, PAL.leafY, 0.95);
    rect(g, x + (fl ? 2 : -1), y + (fl ? 1 : -1), 1, 1, PAL.leafYd, 0.8);
    if (y > 412 && y < 426 && x > 106) rect(g, x - 4, 420, 9, 1, PAL.foam2, (1 - seg(y, 412, 424)) * 0.6);
  }
  const wk = (T % 2.6) / 2.6;
  rect(g, 20 + wk * 240, 60 + hash2(Math.floor(T / 2.6), 45) * 40, 26, 1, PAL.star, 0.09 * (1 - Math.abs(wk * 2 - 1)));
}
function fireflies(g, T) {
  for (let i = 0; i < 6; i++) {
    const x = 30 + hash2(i, 81) * 210 + Math.sin(T * (0.5 + hash2(i, 83) * 0.5) + i * 2.4) * 16;
    const y = 240 + hash2(i, 82) * 150 + Math.cos(T * (0.4 + hash2(i, 84) * 0.4) + i) * 12;
    const bl = 0.5 + 0.5 * Math.sin(T * 2.2 + i * 1.9);
    rect(g, x - 1, y, 4, 2, PAL.fire, bl * 0.25);
    rect(g, x, y, 2, 1, PAL.fire, 0.35 + bl * 0.65);
  }
}
function cattails(g, T) {
  const stalk = (bx, h, ph, head) => {
    const sw = Math.sin(T * 1.1 + ph) * 2;
    for (let s = 0; s < 3; s++) {
      const off = (s / 2) * sw;
      rect(g, bx + off, 480 - h + s * (h / 3), 2, h / 3 + 1, PAL.catStalk);
    }
    if (head) rect(g, bx - 1 + sw, 480 - h - 9, 5, 10, PAL.catHead);
  };
  stalk(260, 54, 0, true); stalk(265, 40, 1.7, true); stalk(255, 30, 3.1, false);
  stalk(112, 26, 2.2, true);
  rect(g, 250, 476, 20, 4, PAL.leafG, 0.8);
  rect(g, 106, 478, 14, 2, PAL.leafG, 0.8);
}

// ———— 课文旁白字幕 ————
const LINES = [
  [0, 3, '山脚下有一道石崖'],
  [3, 6, '崖缝里住着寒号鸟'],
  [6, 9, '石崖前有一条河和大杨树'],
  [9, 12, '大杨树上住着喜鹊'],
];
function subtitle(g, T) {
  for (const [t0, t1, s] of LINES) {
    if (T < t0 || T >= t1) continue;
    const a = Math.min(seg(T, t0, t0 + 0.3), 1 - seg(T, t1 - 0.3, t1));
    if (a <= 0.02) continue;
    return { s, a };
  }
  return null;
}

// ———— 主绘制与镜头 ————
export function drawCaveScene(g, T, pal) {
  sky(g, T);
  pool(g, T);
  cliff(g, T);
  waterfall(g, T);
  mist(g, T);
  poplar(g, T);
  magpie(g, T);
  leaves(g, T);
  fireflies(g, T);
  cattails(g, T);
  cave(g, T);
  hanhaoniao(g, T);
}

// 字幕画在镜头 blit 之后的屏幕空间（1080×1920），不受 zoom 影响
export function drawSubtitleScreen(sg, T) {
  const sub = subtitle(null, T);
  if (!sub) return;
  const { s, a } = sub;
  sg.save();
  sg.imageSmoothingEnabled = false;
  sg.globalAlpha = 0.9 * a;
  sg.fillStyle = '#0a0e24';
  sg.fillRect(0, 1808, 1080, 80);
  sg.restore();
  text(sg, s, 540, 1868, { px: 48, align: 'center', color: PAL.foam, alpha: a });
}

// 镜头：慢漂移呼吸 + 两次推近（瀑布 4.2s / 山洞 8.8s）
export function camAt(T) {
  let zoom = 1.05 + 0.02 * Math.sin(T / 12 * TAU);
  let cx = 135 + 6 * Math.sin(T / 12 * TAU * 2);
  let cy = 240 + 8 * Math.cos(T / 12 * TAU);
  const p1 = pulse(T, 4.2, 0.45), p2 = pulse(T, 8.8, 0.45);
  zoom += p1 * 0.28 + p2 * 0.3;
  cx += (158 - cx) * p1 * 0.6 + (55 - cx) * p2 * 0.6;
  cy += (300 - cy) * p1 * 0.6 + (430 - cy) * p2 * 0.6;
  return { zoom, cx, cy };
}
