const colors = ["#89ded0", "#ffd398", "#9cc4fb"];
const ink = "#a5bfce";
const grid = "#304b5d";
const format = new Intl.NumberFormat("zh-CN", { maximumSignificantDigits: 4 });
const charts = new WeakMap();
const observer = new ResizeObserver(entries => {
  for (const { target } of entries) paint(target, charts.get(target));
});

export function drawChart(canvas, settings) {
  if (!charts.has(canvas)) observer.observe(canvas);
  charts.set(canvas, settings);
  paint(canvas, settings);
}

function paint(canvas, { time, series, xUnit = "ms", cursor, range, band, markers = [] }) {
  const { width, height } = canvas.getBoundingClientRect();
  if (!width || !height || !time.length || !series.length) return;
  const scale = Math.min(devicePixelRatio || 1, 3);
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  const left = width < 420 ? 55 : 68;
  const top = 9;
  const right = width - 11;
  const bottom = height - 34;
  const [start, end] = range || [time[0], time.at(-1)];
  const span = Math.max(end - start, Number.EPSILON);
  const x = value => left + (value - start) / span * (right - left);
  const first = Math.max(0, time.findIndex(value => value >= start) - 1);
  let last = time.findIndex(value => value > end);
  if (last < 0) last = time.length - 1;
  let low = band ? band[0] : Infinity;
  let high = band ? band[1] : -Infinity;
  for (const { values } of series) {
    for (let i = first; i <= last; i++) {
      if (Number.isFinite(values[i])) {
        low = Math.min(low, values[i]);
        high = Math.max(high, values[i]);
      }
    }
  }
  if (!Number.isFinite(low) || !Number.isFinite(high)) return;
  const padding = (high - low) * 0.08 || Math.max(Math.abs(low) * 0.05, 1e-7);
  low -= padding;
  high += padding;
  const y = value => bottom - (value - low) / (high - low) * (bottom - top);
  const stroke = (x1, y1, x2, y2) => {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  };

  ctx.font = '11px "Cascadia Mono", Consolas, monospace';
  ctx.strokeStyle = grid;
  ctx.fillStyle = ink;
  ctx.textBaseline = "middle";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; i++) {
    const value = low + (high - low) * i / 4;
    const position = y(value);
    stroke(left, position, right, position);
    ctx.fillText(axisNumber(value), left - 7, position, left - 9);
  }
  const intervals = width < 420 ? 4 : 6;
  for (let i = 0; i <= intervals; i++) {
    const value = start + (end - start) * i / intervals;
    const position = x(value);
    stroke(position, top, position, bottom);
    ctx.textAlign = i === intervals ? "right" : i === 0 ? "left" : "center";
    ctx.fillText(axisNumber(xUnit === "ms" ? value * 1000 : value), position, bottom + 12);
  }
  ctx.textAlign = "right";
  ctx.fillText(`时间（${xUnit}）`, right, height - 6);

  ctx.save();
  ctx.beginPath();
  ctx.rect(left, top, right - left + 1, bottom - top);
  ctx.clip();
  if (band) {
    ctx.fillStyle = "#89ded025";
    ctx.fillRect(left, y(band[1]), right - left, y(band[0]) - y(band[1]));
  }
  for (const [index, { color, values, dashed, stepped }] of series.entries()) {
    ctx.strokeStyle = color || colors[index % colors.length];
    ctx.lineWidth = 1.7;
    ctx.setLineDash(dashed ? [6, 4] : []);
    ctx.beginPath();
    let connected = false;
    for (let i = first; i <= last; i++) {
      if (!Number.isFinite(values[i])) {
        connected = false;
        continue;
      }
      if (connected) {
        if (stepped) ctx.lineTo(x(time[i]), y(values[i - 1]));
        ctx.lineTo(x(time[i]), y(values[i]));
      } else ctx.moveTo(x(time[i]), y(values[i]));
      connected = true;
    }
    ctx.stroke();
    if (first === last && Number.isFinite(values[first])) {
      ctx.fillStyle = ctx.strokeStyle;
      ctx.beginPath();
      ctx.arc(x(time[first]), y(values[first]), 3, 0, 2 * Math.PI);
      ctx.fill();
    }
  }
  ctx.setLineDash([4, 3]);
  ctx.lineWidth = 1;
  for (const marker of markers) {
    if (!Number.isFinite(marker.time)) continue;
    ctx.strokeStyle = marker.color || colors[1];
    stroke(x(marker.time), top, x(marker.time), bottom);
  }
  if (Number.isFinite(cursor)) {
    ctx.strokeStyle = "#d5e9f1";
    stroke(x(cursor), top, x(cursor), bottom);
  }
  ctx.restore();
}

function axisNumber(value) {
  const magnitude = Math.abs(value);
  return magnitude && (magnitude < 0.001 || magnitude >= 1e6) ? value.toExponential(1) : format.format(value);
}
