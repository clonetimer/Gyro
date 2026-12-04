const channels = {
  rotation_rate: "输入角速度",
  estimated_rotation_rate: "输出角速度",
  beat_frequency: "拍频",
  frequency_shift: "频移",
  phase_output: "单步相位变化",
  accumulated_phase: "累积相位",
};

const metricLabels = {
  dynamic_range: ["输出角速度峰值", "rad/s"],
  noise_floor: ["零转速噪声", "rad/s"],
  scale_factor_nonlinearity: ["标度因数非线性度", "%"],
  bias_stability: ["零偏稳定性", "rad/s"],
  angle_random_walk: ["角随机游走", "rad/√s"],
  bandwidth: ["带宽", "Hz"],
};

function showNumber(value, unit) {
  if (!Number.isFinite(value)) return "—";
  const number = Math.abs(value) > 0 && Math.abs(value) < 0.00001
    ? value.toExponential(3)
    : value.toLocaleString("zh-CN", {maximumFractionDigits: 6});
  return number + " " + unit;
}

function parseMeasurement(value, remote = false) {
  const source = value?.signals ?? value;
  const time = source?.time;
  if (!Array.isArray(time) || !time.length
      || !time.every((item, index) => Number.isFinite(item) && (!index || item > time[index - 1]))) {
    throw new Error("遥测需要包含递增的时间采样。");
  }
  const signals = {time};
  for (const key of Object.keys(channels)) {
    const values = key === "rotation_rate" ? source[key] ?? source.true_rotation_rate : source[key];
    if (values == null) continue;
    if (!Array.isArray(values) || values.length !== time.length || !values.every(Number.isFinite)) {
      throw new Error(channels[key] + "与时间采样不一致。");
    }
    signals[key] = values;
  }
  if (Object.keys(signals).length === 1) throw new Error("文件中没有可显示的测量信号。");

  const declaredCount = value.metadata?.sample_count;
  const sampleCount = Number.isInteger(declaredCount) && declaredCount >= time.length ? declaredCount : time.length;
  const indices = value.indices ?? null;
  if (indices !== null && (!Array.isArray(indices) || indices.length !== time.length
      || !indices.every((item, index) => Number.isInteger(item) && item >= 0
        && item < sampleCount && (!index || item > indices[index - 1])))) {
    throw new Error("遥测帧号与时间采样不一致。");
  }
  if (sampleCount > time.length && !indices) throw new Error("遥测缺少原始帧号。");
  if (remote && typeof value.run_id !== "string") throw new Error("仿真响应缺少运行编号。");
  return {signals, metrics: value.metrics ?? {}, sampleCount, indices, runId: remote ? value.run_id : null};
}

function plotSignals(signals) {
  const count = signals.time.length;
  if (count <= 5000) return signals;
  const positions = Array.from({length: 5000}, (_, index) => Math.round(index * (count - 1) / 4999));
  return Object.fromEntries(Object.entries(signals).map(([key, values]) => [
    key, positions.map(position => values[position]),
  ]));
}

export function mountMeasurement(container, api, drawChart) {
  container.innerHTML = `
    <div class="workspace-grid">
      <section class="panel">
        <h2>测量设置</h2>
        <form id="gyro-measurement-form">
          <div class="field-grid">
            <label><span id="measurement-profile-label">角速度输入</span>
              <select name="rotation_profile" aria-labelledby="measurement-profile-label">
                <option value="sine">正弦</option><option value="step">阶跃</option>
                <option value="ramp">斜坡</option><option value="random">随机</option>
              </select>
            </label>
            <label>角速度幅值（rad/s）<input name="rotation_amplitude" type="number" step="any" required></label>
            <label>时长（s）<input name="duration" type="number" step="any" min="0" required></label>
            <label>采样率（Hz）<input name="sample_rate" type="number" step="any" min="0" required></label>
            <label><span id="measurement-noise-label">噪声</span>
              <select name="noise_enabled" aria-labelledby="measurement-noise-label">
                <option value="true">启用</option><option value="false">关闭</option>
              </select>
            </label>
            <label>噪声水平<input name="noise_level" type="number" step="any" min="0" max="1" required></label>
          </div>
          <div class="actions">
            <button class="button" type="submit" data-measure="run" disabled>运行仿真</button>
            <button class="button secondary" type="button" data-measure="import">导入遥测</button>
            <input data-measure="file" type="file" accept=".json,application/json" aria-label="导入遥测 JSON" hidden>
          </div>
          <p class="status" data-measure="status" role="status">正在读取配置…</p>
        </form>
      </section>
      <section class="panel">
        <h2>遥测与回放</h2>
        <p class="status" data-measure="source">运行仿真或导入遥测，即可查看曲线。</p>
        <div data-measure="result" hidden>
          <dl class="readings">
            <div><dt>输入角速度</dt><dd data-measure="input">—</dd></div>
            <div><dt>输出角速度</dt><dd data-measure="estimate">—</dd></div>
            <div><dt>拍频</dt><dd data-measure="current-beat">—</dd></div>
            <div data-measure="phase-reading"><dt>累积相位</dt><dd data-measure="phase">—</dd></div>
          </dl>
          <div class="experiment-switch" role="group" aria-label="遥测曲线">
            <button class="button secondary" type="button" data-measure="rate" aria-pressed="true">角速度</button>
            <button class="button secondary" type="button" data-measure="beat" aria-pressed="false">拍频</button>
          </div>
          <figure class="plot" data-measure="figure">
            <figcaption data-measure="caption">角速度（rad/s）</figcaption>
            <canvas data-measure="plot" role="img" aria-label="角速度曲线"></canvas>
          </figure>
          <label>时间游标
            <input data-measure="cursor" type="range" min="0" max="0" step="1" value="0">
          </label>
          <output class="status" data-measure="position"></output>
          <div class="actions">
            <button class="button secondary" type="button" data-measure="previous">上一帧</button>
            <button class="button secondary" type="button" data-measure="next">下一帧</button>
            <label data-measure="format-label"><span id="measurement-format-label">导出格式</span>
              <select data-measure="format" aria-labelledby="measurement-format-label">
                <option value="json">JSON</option><option value="csv">CSV</option><option value="jsonl">JSONL</option>
              </select>
            </label>
            <button class="button secondary" type="button" data-measure="download">下载遥测 JSON</button>
          </div>
          <details data-measure="metrics-block">
            <summary>测量指标</summary>
            <dl class="readings" data-measure="metrics"></dl>
          </details>
        </div>
      </section>
    </div>`;

  const view = name => container.querySelector('[data-measure="' + name + '"]');
  const form = container.querySelector("form");
  const fields = form.elements;
  const cursor = view("cursor");
  const chart = view("plot");
  let measurement = null;
  let plotted = null;
  let importedFile = null;
  let activePlot = "rate";
  let cursorTime;
  let frameRequest = 0;
  let configured = false;
  let busy = false;
  let cache = null;
  const pending = new Map();

  function renderChart() {
    if (!plotted || !chart.clientWidth) return;
    const beat = activePlot === "beat";
    const names = beat ? ["beat_frequency"] : ["estimated_rotation_rate", "rotation_rate"];
    const series = names.filter(name => plotted[name]).map(name => ({
      label: channels[name], values: plotted[name], dashed: name === "rotation_rate",
    }));
    if (!series.length) return;
    const legend = series.map(item => (item.dashed ? "虚线 " : "实线 ") + item.label).join(" · ");
    view("caption").textContent = beat ? "拍频（Hz）" : "角速度（rad/s） · " + legend;
    chart.setAttribute("aria-label", series.map(item => item.label).join("和") + "曲线");
    const xUnit = plotted.time.at(-1) - plotted.time[0] < 1 ? "ms" : "s";
    drawChart(chart, {time: plotted.time, series, unit: beat ? "Hz" : "rad/s", xUnit, cursor: cursorTime});
  }

  function selectPlot(name) {
    activePlot = name;
    view("rate").setAttribute("aria-pressed", String(name === "rate"));
    view("beat").setAttribute("aria-pressed", String(name === "beat"));
    renderChart();
  }

  function showFrame(signals, position, originalIndex) {
    cursorTime = signals.time[position];
    const frame = cursorTime.toFixed(6) + " s · 第 " + (originalIndex + 1).toLocaleString("zh-CN")
      + " / " + measurement.sampleCount.toLocaleString("zh-CN") + " 帧";
    view("position").textContent = frame;
    cursor.setAttribute("aria-valuetext", frame);
    view("input").textContent = showNumber(signals.rotation_rate?.[position], "rad/s");
    view("estimate").textContent = showNumber(signals.estimated_rotation_rate?.[position], "rad/s");
    view("current-beat").textContent = showNumber(signals.beat_frequency?.[position], "Hz");
    view("phase").textContent = showNumber(signals.accumulated_phase?.[position], "rad");
    renderChart();
  }

  async function seek(position) {
    if (!measurement) return;
    const current = ++frameRequest;
    const result = measurement;
    cursor.value = String(position);
    view("previous").disabled = position === 0;
    view("next").disabled = position === Number(cursor.max);
    if (!result.runId || result.signals.time.length === result.sampleCount) {
      showFrame(result.signals, position, result.indices?.[position] ?? position);
      return;
    }
    const previewPosition = result.indices.indexOf(position);
    if (previewPosition !== -1) {
      showFrame(result.signals, previewPosition, position);
      return;
    }
    const block = Math.floor(position / 512) * 512;
    const key = result.runId + ":" + block;
    try {
      if (cache?.key !== key) {
        view("position").textContent = "正在读取第 " + (position + 1).toLocaleString("zh-CN") + " 帧…";
        if (!pending.has(key)) {
          const count = Math.min(512, result.sampleCount - block);
          pending.set(key, api("/api/runs/" + encodeURIComponent(result.runId) + "/samples?start="
            + block + "&count=" + count).finally(() => pending.delete(key)));
        }
        const response = await pending.get(key);
        if (current !== frameRequest) return;
        cache = {key, response};
      }
      const offset = position - block;
      if (cache.response.indices[offset] !== position) throw new Error("服务器返回的帧号与游标不一致。");
      showFrame(cache.response.signals, offset, position);
    } catch (error) {
      if (current === frameRequest) view("position").textContent = "该帧读取失败。 " + error.message;
    }
  }

  function loadResult(result, file = null) {
    frameRequest++;
    measurement = result;
    plotted = plotSignals(result.signals);
    importedFile = file;
    view("format-label").hidden = Boolean(file);
    view("format").value = "json";
    view("download").textContent = "下载遥测 JSON";
    cache = null;
    const sampleCount = result.runId ? result.sampleCount : result.signals.time.length;
    view("source").textContent = (file ? file.name : "本次仿真") + " · " + sampleCount.toLocaleString("zh-CN")
      + " 帧" + (sampleCount < result.sampleCount ? "可回放（预览文件）" : "");
    view("result").hidden = false;
    cursor.max = String(sampleCount - 1);
    cursor.disabled = sampleCount === 1;
    view("rate").hidden = !result.signals.rotation_rate && !result.signals.estimated_rotation_rate;
    view("beat").hidden = !result.signals.beat_frequency;
    view("figure").hidden = view("rate").hidden && view("beat").hidden;
    view("phase-reading").hidden = !result.signals.accumulated_phase;
    cursorTime = undefined;
    selectPlot(view("rate").hidden ? "beat" : "rate");
    const metrics = view("metrics");
    metrics.replaceChildren();
    for (const [name, [label, unit]] of Object.entries(metricLabels)) {
      if (!Object.hasOwn(result.metrics, name)) continue;
      const row = document.createElement("div");
      const term = document.createElement("dt");
      const definition = document.createElement("dd");
      term.textContent = label;
      definition.textContent = showNumber(result.metrics[name], unit);
      row.append(term, definition);
      metrics.append(row);
    }
    view("metrics-block").hidden = metrics.childElementCount === 0;
    void seek(0);
  }

  function showStatus(text, error = false) {
    view("status").textContent = text;
    view("status").dataset.error = String(error);
  }

  function updateControls() {
    view("run").disabled = !configured || busy;
    view("import").disabled = busy;
  }

  fields.noise_enabled.addEventListener("change", () => {
    fields.noise_level.disabled = fields.noise_enabled.value === "false";
  });
  api("/api/config").then(config => {
    const defaults = config.simulation;
    const profiles = config.options?.rotation_profiles;
    if (profiles) fields.rotation_profile.replaceChildren(...Object.entries(profiles).map(([key, label]) => new Option(label, key)));
    for (const name of ["rotation_profile", "rotation_amplitude", "duration", "sample_rate", "noise_enabled"]) {
      fields[name].value = String(defaults[name]);
    }
    fields.noise_level.value = String(defaults.noise_level ?? 0.5);
    fields.noise_level.disabled = fields.noise_enabled.value === "false";
    configured = true;
    updateControls();
    if (!busy) showStatus("");
  }).catch(error => showStatus("读取配置失败。 " + error.message, true));

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (!configured || busy) return;
    busy = true;
    updateControls();
    showStatus("正在运行仿真…");
    try {
      const body = {
        rotation_profile: fields.rotation_profile.value,
        rotation_amplitude: fields.rotation_amplitude.valueAsNumber,
        duration: fields.duration.valueAsNumber,
        sample_rate: fields.sample_rate.valueAsNumber,
        noise_enabled: fields.noise_enabled.value === "true",
        noise_level: fields.noise_level.valueAsNumber,
      };
      loadResult(parseMeasurement(await api("/api/runs", {method: "POST", body}), true));
      showStatus("仿真完成。");
    } catch (error) {
      showStatus("仿真失败。 " + error.message, true);
    } finally {
      busy = false;
      updateControls();
    }
  });

  view("import").addEventListener("click", () => view("file").click());
  view("file").addEventListener("change", async event => {
    const [file] = event.target.files;
    event.target.value = "";
    if (!file || busy) return;
    busy = true;
    updateControls();
    showStatus("正在读取遥测…");
    try {
      loadResult(parseMeasurement(JSON.parse(await file.text())), file);
      showStatus("遥测已导入。");
    } catch (error) {
      showStatus("导入失败。 " + error.message, true);
    } finally {
      busy = false;
      updateControls();
    }
  });

  view("download").addEventListener("click", () => {
    const link = document.createElement("a");
    if (importedFile) {
      link.href = URL.createObjectURL(importedFile);
      link.download = importedFile.name;
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    } else {
      const format = view("format").value;
      link.href = "/api/runs/" + encodeURIComponent(measurement.runId) + "/export?format=" + format;
      link.download = "陀螺测量-" + measurement.runId + "." + format;
    }
    link.click();
  });
  view("format").addEventListener("change", () => {
    view("download").textContent = "下载遥测 " + view("format").value.toUpperCase();
  });
  view("rate").addEventListener("click", () => selectPlot("rate"));
  view("beat").addEventListener("click", () => selectPlot("beat"));
  cursor.addEventListener("input", () => void seek(cursor.valueAsNumber));
  view("previous").addEventListener("click", () => void seek(cursor.valueAsNumber - 1));
  view("next").addEventListener("click", () => void seek(cursor.valueAsNumber + 1));
  new ResizeObserver(renderChart).observe(chart);
}
