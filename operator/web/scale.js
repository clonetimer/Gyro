const profiles = {
  zero: "零速",
  positive: "恒定正转",
  negative: "恒定反转",
  step: "角速度阶跃",
  sine: "低速正弦过零",
};
const rates = [5000, 10000, 20000];
const signalColor = "#89ded0";
const referenceColor = "#ffd398";
const frameNumber = new Intl.NumberFormat("zh-CN", {maximumFractionDigits: 0});
const precise = new Intl.NumberFormat("zh-CN", {minimumFractionDigits: 6, maximumFractionDigits: 6});

function rateOptions(initial) {
  return rates.map(rate => `<option value="${rate}"${rate === initial ? " selected" : ""}>${rate / 1000} kHz</option>`).join("");
}

export function mountScale(container, api, drawChart) {
  container.innerHTML = `
    <div class="workspace-grid">
      <aside class="panel">
        <form id="scale-form">
          <h2>校核工况</h2>
          <label>角速度输入
            <select name="profile">
              ${Object.entries(profiles).map(([value, label]) => `<option value="${value}"${value === "step" ? " selected" : ""}>${label}</option>`).join("")}
            </select>
          </label>
          <label>角速度幅值（rad/s）
            <input name="amplitude" type="number" value="0.14" min="0" max="10000" step="any" required>
          </label>
          <div class="field-grid">
            <label>主采样率<select name="rate">${rateOptions(5000)}</select></label>
            <label>对照采样率<select name="comparison_rate">${rateOptions(20000)}</select></label>
          </div>
          <button class="button" type="submit">运行校核</button>
        </form>
      </aside>
      <div class="result-column">
        <p class="status" id="scale-status" role="status">运行校核后查看拍频曲线和原始帧。</p>
        <div id="scale-result" hidden>
          <dl class="readings" aria-label="当前原始帧读数">
            <div><dt>主采样时刻</dt><dd id="scale-frame-time"></dd></div>
            <div><dt>输入角速度</dt><dd id="scale-frame-rotation"></dd></div>
            <div><dt>仿真拍频</dt><dd id="scale-frame-beat"></dd></div>
            <div><dt>对照拍频</dt><dd id="scale-frame-comparison"></dd></div>
          </dl>
          <div class="plot" role="group" aria-label="原始帧浏览">
            <div class="actions">
              <button type="button" class="secondary" id="scale-previous">上一帧</button>
              <button type="button" class="secondary" id="scale-next">下一帧</button>
              <output id="scale-frame-number" class="note" for="scale-cursor"></output>
            </div>
            <label for="scale-cursor">主采样原始帧</label>
            <input type="range" id="scale-cursor" min="0" max="0" step="1" value="0">
          </div>
          <figure class="plot">
            <figcaption id="scale-beat-caption"></figcaption>
            <div class="actions note" aria-label="拍频曲线图例">
              <span><span aria-hidden="true" style="color:${signalColor}">━</span> 仿真</span>
              <span><span aria-hidden="true" style="color:${referenceColor}">┄</span> 理论</span>
            </div>
            <canvas id="scale-beat-chart" role="img" aria-label="理论与仿真拍频偏移曲线"></canvas>
          </figure>
          <dl class="readings" aria-label="标度与误差">
            <div><dt>仿真拟合标度</dt><dd id="scale-fit"></dd></div>
            <div><dt>几何理论标度</dt><dd id="scale-theory"></dd></div>
            <div><dt>理论最大偏差</dt><dd id="scale-reference-error"></dd></div>
            <div><dt>采样率间最大偏差</dt><dd id="scale-rate-error"></dd></div>
            <div><dt>零速拍频</dt><dd id="scale-bias"></dd></div>
          </dl>
          <details class="panel" id="scale-rotation-detail">
            <summary id="scale-rotation-caption">输入角速度曲线</summary>
            <canvas id="scale-rotation-chart" role="img" aria-label="原始采样的输入角速度曲线"></canvas>
          </details>
        </div>
      </div>
    </div>`;

  const element = id => container.querySelector(`#scale-${id}`);
  const form = element("form");
  const {profile, amplitude} = form.elements;
  const submit = form.querySelector('button[type="submit"]');
  const resultPanel = element("result");
  const status = element("status");
  const cursor = element("cursor");
  const previous = element("previous");
  const next = element("next");
  const beatChart = element("beat-chart");
  const rotationChart = element("rotation-chart");
  const rotationDetails = element("rotation-detail");
  let result = null;
  let index = 0;
  let beatPlot;
  let rotationPlot;
  let sharedStride;
  let scheduledFrame;

  function showReading(id, value, unit, format = value => precise.format(value)) {
    const reading = element(id);
    const number = document.createElement("span");
    const suffix = document.createElement("span");
    const text = format(value);
    number.textContent = text.length <= 16 ? text : value.toExponential(7);
    number.style.whiteSpace = suffix.style.whiteSpace = "nowrap";
    number.style.fontSize = "clamp(0.8125rem, 2.45vw, 0.98rem)";
    suffix.style.fontSize = "0.84em";
    suffix.textContent = unit;
    reading.replaceChildren(number, " ", suffix);
    reading.title = `${text} ${unit}`;
  }

  function drawCharts() {
    if (!result || scheduledFrame !== undefined) return;
    scheduledFrame = requestAnimationFrame(() => {
      scheduledFrame = undefined;
      const t = result.time[index];
      if (beatChart.clientWidth) drawChart(beatChart, {...beatPlot, cursor: t});
      if (rotationDetails.open && rotationChart.clientWidth) {
        drawChart(rotationChart, {...rotationPlot, cursor: t});
      }
    });
  }

  function showFrame(frame) {
    if (!result) return;
    index = Math.min(Math.max(frame, 0), result.time.length - 1);
    cursor.value = index;
    const number = `${frameNumber.format(index + 1)} / ${frameNumber.format(result.time.length)} 帧`;
    const time = `${(result.time[index] * 1000).toFixed(3)} ms`;
    cursor.setAttribute("aria-valuetext", `${number}，${time}`);
    previous.disabled = index === 0;
    next.disabled = index === result.time.length - 1;
    element("frame-number").textContent = number;
    element("frame-time").textContent = time;
    element("frame-rotation").textContent = `${Number(result.rotation[index].toPrecision(6))} rad/s`;
    showReading("frame-beat", result.beat_hz[index], "Hz");
    const comparison = index % sharedStride === 0 ? result.comparison_beat_hz[index / sharedStride] : undefined;
    if (comparison === undefined) {
      element("frame-comparison").textContent = "此时刻无样本";
      element("frame-comparison").removeAttribute("title");
    } else {
      showReading("frame-comparison", comparison, "Hz");
    }
    drawCharts();
  }

  function showResult(data) {
    result = data;
    sharedStride = result.rate / Math.min(result.rate, result.comparison_rate);
    const beatOffset = result.beat_hz.map(value => value - result.bias_hz);
    const beatPeak = Math.max(...beatOffset.map(Math.abs));
    const rotationPeak = Math.max(...result.rotation.map(Math.abs));
    const beatFactor = beatPeak >= 1000 ? 0.001 : 1;
    const rotationFactor = rotationPeak > 0 && rotationPeak < 0.001 ? 1e6 : 1;
    beatPlot = {
      time: result.time, xUnit: "ms", unit: beatFactor === 1 ? "Hz" : "kHz",
      series: [
        {label: "仿真", values: beatOffset.map(value => value * beatFactor), color: signalColor},
        {label: "理论", values: result.reference_beat_hz.map(value => (value - result.bias_hz) * beatFactor), color: referenceColor, dashed: true},
      ],
    };
    rotationPlot = {
      time: result.time, xUnit: "ms", unit: rotationFactor === 1 ? "rad/s" : "µrad/s",
      series: [{label: "输入角速度", values: result.rotation.map(value => value * rotationFactor), color: signalColor}],
    };
    element("beat-caption").textContent = `相对零速的拍频偏移（${beatPlot.unit}）`;
    element("rotation-caption").textContent = `输入角速度曲线（${rotationPlot.unit}）`;
    const compact = value => String(Number(value.toPrecision(4)));
    if (result.measured_scale === null) {
      element("fit").textContent = "恒速工况无法拟合";
      element("fit").removeAttribute("title");
    } else {
      showReading("fit", result.measured_scale, "Hz/(rad/s)");
    }
    showReading("theory", result.reference_scale, "Hz/(rad/s)");
    showReading("reference-error", result.reference_max_error_hz, "Hz", compact);
    showReading("rate-error", result.comparison_max_error_hz, "Hz", compact);
    showReading("bias", result.bias_hz, "Hz");
    cursor.max = result.time.length - 1;
    resultPanel.hidden = false;
    showFrame(0);
  }

  function setStatus(text, error = false) {
    status.textContent = text;
    status.dataset.error = String(error);
  }

  profile.addEventListener("change", () => {
    amplitude.disabled = profile.value === "zero";
    if (!amplitude.disabled) amplitude.value = profile.value === "sine" ? "0.00001" : "0.14";
  });
  cursor.addEventListener("input", () => showFrame(Number(cursor.value)));
  previous.addEventListener("click", () => showFrame(index - 1));
  next.addEventListener("click", () => showFrame(index + 1));
  rotationDetails.addEventListener("toggle", drawCharts);

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const settings = {
      profile: profile.value,
      amplitude: amplitude.disabled ? 0.14 : amplitude.valueAsNumber,
      rate: Number(form.elements.rate.value),
      comparison_rate: Number(form.elements.comparison_rate.value),
    };
    if (!(settings.amplitude > 0)) {
      setStatus("请输入大于零的角速度幅值。", true);
      return;
    }
    if (settings.rate === settings.comparison_rate) {
      setStatus("请选择两种不同的采样率。", true);
      return;
    }
    submit.disabled = true;
    submit.textContent = "校核中…";
    setStatus("正在计算两档采样率的拍频。");
    try {
      const data = await api("/api/scale", {method: "POST", body: settings});
      showResult(data);
      const input = data.profile === "zero" ? profiles.zero : `${profiles[data.profile]} ${data.amplitude} rad/s`;
      setStatus(`${input}，主采样 ${data.rate / 1000} kHz，对照 ${data.comparison_rate / 1000} kHz。`);
    } catch (error) {
      setStatus(error.message || "校核失败。", true);
    } finally {
      submit.disabled = false;
      submit.textContent = "运行校核";
    }
  });
}
