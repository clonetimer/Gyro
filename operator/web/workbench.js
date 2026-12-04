import { drawChart } from "./chart.js";
import { mountMeasurement } from "./measurement.js";
import { mountScale } from "./scale.js";

export async function api(path, { method = "GET", body } = {}) {
  const response = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const value = response.headers.get("content-type")?.includes("application/json") ? await response.json() : {};
  if (!response.ok) {
    const detail = value.detail;
    const message = Array.isArray(detail) ? detail.map(item => item.msg).join("；") : detail;
    throw new Error(message || `请求失败（${response.status}）`);
  }
  return value;
}

const byId = id => document.getElementById(id);
const routes = {
  measurement: () => mountMeasurement(byId("measurement-content"), api, drawChart),
  scale: () => mountScale(byId("scale-content"), api, drawChart),
  loops: mountLoops,
};
const started = new Set();
const routeSections = Array.from(document.querySelectorAll("main > section"));
const links = Array.from(document.querySelectorAll("nav a"));

function navigate() {
  const hash = location.hash.slice(1);
  const id = Object.hasOwn(routes, hash) ? hash : "measurement";
  for (const section of routeSections) section.hidden = section.id !== id;
  for (const link of links) {
    if (link.hash === `#${id}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (!started.has(id)) {
    started.add(id);
    routes[id]();
  }
}

function mountLoops() {
  const state = {
    lock: { form: byId("lock-form"), result: null, render: renderLock },
    dither: { form: byId("dither-form"), result: null, render: renderDither },
  };
  const switches = Array.from(byId("loop-switch").querySelectorAll("button"));
  const status = byId("loop-status");
  let active = "lock";

  function show() {
    for (const button of switches) button.setAttribute("aria-pressed", button.dataset.experiment === active);
    for (const [id, entry] of Object.entries(state)) {
      entry.form.hidden = active !== id;
      byId(`${id}-result`).hidden = active !== id || !entry.result;
    }
    const current = state[active];
    status.textContent = current.message || "运行试验后查看原始采样曲线。";
    status.dataset.error = Boolean(current.error);
    if (current.result) current.render(current.result);
  }

  for (const button of switches) button.addEventListener("click", () => {
    active = button.dataset.experiment;
    show();
  });
  register("lock", "/api/loops/frequency-lock", data => ({
    freq_perturbation: Number(data.get("offset")), duration: 0.1,
    sample_rate: Number(data.get("rate")), lock_threshold_hz: 1, lock_hold_s: 0.01,
  }));
  register("dither", "/api/loops/dither", data => ({
    waveform: data.get("waveform"), frequency_hz: 500, amplitude: 0.5,
    sample_rate: Number(data.get("rate")), cutoff_hz: 100, duration: 0.2,
    rotation_amplitude: 0.1, rotation_frequency_hz: 10, lock_in_threshold: 0.12,
  }));
  show();

  function register(id, endpoint, values) {
    const entry = state[id];
    entry.form.addEventListener("submit", async event => {
      event.preventDefault();
      const submit = entry.form.querySelector("button");
      if (submit.disabled) return;
      const body = values(new FormData(entry.form));
      entry.result = null;
      entry.error = false;
      entry.message = "正在计算原始采样…";
      for (const field of entry.form.elements) field.disabled = true;
      show();
      try {
        entry.result = await api(endpoint, { method: "POST", body });
        entry.message = id === "lock" && !entry.result.settled ? "本次工况未保持锁定。" : "试验完成";
      } catch (error) {
        entry.message = error.message;
        entry.error = true;
      } finally {
        for (const field of entry.form.elements) field.disabled = false;
        show();
      }
    });
    entry.form.addEventListener("change", () => {
      entry.result = null;
      entry.message = "";
      entry.error = false;
      show();
    });
  }
}

const number = new Intl.NumberFormat("zh-CN", { maximumSignificantDigits: 5 });
const count = new Intl.NumberFormat("zh-CN");
const ms = time => time == null ? "未锁定" : `${number.format(time * 1000)} ms`;
const frames = (length, rate) => `${count.format(length)} 帧 · ${number.format(1000 / rate)} ms/帧`;

function renderLock(data) {
  byId("lock-time").textContent = ms(data.lock_time_s);
  byId("lock-confirmed").textContent = ms(data.lock_confirmed_time_s);
  const steady = data.steady_error_hz;
  byId("lock-steady").textContent = steady == null ? "—" : `${steady.toExponential(4)} Hz`;
  byId("lock-samples").textContent = frames(data.time.length, data.sample_rate_hz);
  drawChart(byId("lock-chart"), {
    time: data.time,
    series: [{ label: "频差", values: data.freq_error }],
    unit: "Hz",
    band: [-data.lock_threshold_hz, data.lock_threshold_hz],
    markers: [{ time: data.lock_confirmed_time_s }],
  });
}

function renderDither(data) {
  byId("dither-rate").textContent = `${number.format(data.sample_rate / 1000)} kHz`;
  byId("dither-cycle").textContent = `${number.format(data.sample_rate / 500)} 个样本`;
  byId("dither-samples").textContent = frames(data.time.length, data.sample_rate);
  drawChart(byId("dither-chart"), {
    time: data.time,
    series: [{ label: "抖动角速度", values: data.dither_signal, stepped: data.configuration.waveform === "square" }],
    unit: "rad/s",
    range: [0, 0.01],
  });
  drawChart(byId("filter-chart"), {
    time: data.time,
    series: [{ label: "低通输出", values: data.demodulated, color: "#ffd398" }],
    unit: "rad²/s²",
  });
}

window.addEventListener("hashchange", navigate);
navigate();
