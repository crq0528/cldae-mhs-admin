/**
 * CLDAE emotion timeline charts for thesis-friendly screenshots.
 * Expects Chart.js (global Chart) already loaded.
 */
(function (global) {
  const COLORS = {
    moved: "#2563eb",
    anger: "#dc2626",
    nervousness: "#d97706",
    movedFill: "rgba(37, 99, 235, 0.12)",
    angerFill: "rgba(220, 38, 38, 0.12)",
    nervousnessFill: "rgba(217, 119, 6, 0.12)",
  };

  const LABEL_CN = { moved: "感动", anger: "愤怒", nervousness: "紧张" };

  function destroyIfAny(chart) {
    if (chart) chart.destroy();
  }

  function renderProbabilityTimeline(canvas, records, title) {
    if (!canvas || !records || !records.length) return null;
    const labels = records.map((r) => r.t);
    const existing = canvas._chartInstance;
    destroyIfAny(existing);

    const chart = new Chart(canvas, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "感动 P(moved)",
            data: records.map((r) => +(r.prob_moved * 100).toFixed(1)),
            borderColor: COLORS.moved,
            backgroundColor: COLORS.movedFill,
            borderWidth: 2.5,
            tension: 0.35,
            pointRadius: 3,
            pointHoverRadius: 5,
            fill: false,
          },
          {
            label: "愤怒 P(anger)",
            data: records.map((r) => +(r.prob_anger * 100).toFixed(1)),
            borderColor: COLORS.anger,
            backgroundColor: COLORS.angerFill,
            borderWidth: 2.5,
            tension: 0.35,
            pointRadius: 3,
            pointHoverRadius: 5,
            fill: false,
          },
          {
            label: "紧张 P(nervousness)",
            data: records.map((r) => +(r.prob_nervousness * 100).toFixed(1)),
            borderColor: COLORS.nervousness,
            backgroundColor: COLORS.nervousnessFill,
            borderWidth: 2.5,
            tension: 0.35,
            pointRadius: 3,
            pointHoverRadius: 5,
            fill: false,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          title: {
            display: !!title,
            text: title || "",
            font: { size: 15, weight: "600" },
            color: "#0f172a",
            padding: { bottom: 12 },
          },
          legend: {
            position: "top",
            labels: { usePointStyle: true, boxWidth: 8, font: { size: 12 } },
          },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(1)}%`,
            },
          },
        },
        scales: {
          x: {
            title: { display: true, text: "时间（采样窗口）", color: "#64748b", font: { size: 12 } },
            ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 12, color: "#64748b" },
            grid: { color: "rgba(148, 163, 184, 0.25)" },
          },
          y: {
            min: 0,
            max: 100,
            title: { display: true, text: "类别概率 (%)", color: "#64748b", font: { size: 12 } },
            ticks: { callback: (v) => v + "%", color: "#64748b" },
            grid: { color: "rgba(148, 163, 184, 0.25)" },
          },
        },
      },
    });
    canvas._chartInstance = chart;
    return chart;
  }

  function renderEmotionDistribution(canvas, records, title) {
    if (!canvas || !records || !records.length) return null;
    const counts = { moved: 0, anger: 0, nervousness: 0 };
    records.forEach((r) => {
      if (counts[r.label] !== undefined) counts[r.label] += 1;
    });
    const total = records.length || 1;
    const existing = canvas._chartInstance;
    destroyIfAny(existing);

    const chart = new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: ["感动", "愤怒", "紧张"],
        datasets: [
          {
            data: [counts.moved, counts.anger, counts.nervousness],
            backgroundColor: [COLORS.moved, COLORS.anger, COLORS.nervousness],
            borderWidth: 2,
            borderColor: "#fff",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          title: {
            display: !!title,
            text: title || "",
            font: { size: 15, weight: "600" },
            color: "#0f172a",
            padding: { bottom: 8 },
          },
          legend: {
            position: "bottom",
            labels: {
              usePointStyle: true,
              generateLabels: (chart) => {
                const data = chart.data.datasets[0].data;
                return chart.data.labels.map((label, i) => ({
                  text: `${label} ${data[i]}次 (${((data[i] / total) * 100).toFixed(0)}%)`,
                  fillStyle: chart.data.datasets[0].backgroundColor[i],
                  strokeStyle: "#fff",
                  lineWidth: 1,
                  hidden: false,
                  index: i,
                }));
              },
            },
          },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const n = ctx.parsed;
                return `${ctx.label}: ${n} 次 (${((n / total) * 100).toFixed(1)}%)`;
              },
            },
          },
        },
      },
    });
    canvas._chartInstance = chart;
    return chart;
  }

  function renderConfidenceTimeline(canvas, records, title) {
    if (!canvas || !records || !records.length) return null;
    const existing = canvas._chartInstance;
    destroyIfAny(existing);

    const pointColors = records.map((r) => COLORS[r.label] || "#64748b");
    const chart = new Chart(canvas, {
      type: "line",
      data: {
        labels: records.map((r) => r.t),
        datasets: [
          {
            label: "识别置信度",
            data: records.map((r) => +(r.confidence * 100).toFixed(1)),
            borderColor: "#0f172a",
            backgroundColor: "rgba(15, 23, 42, 0.06)",
            borderWidth: 2,
            tension: 0.25,
            fill: true,
            pointBackgroundColor: pointColors,
            pointBorderColor: "#fff",
            pointBorderWidth: 1.5,
            pointRadius: 4,
            pointHoverRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          title: {
            display: !!title,
            text: title || "",
            font: { size: 15, weight: "600" },
            color: "#0f172a",
            padding: { bottom: 12 },
          },
          legend: { display: false },
          tooltip: {
            callbacks: {
              afterLabel: (ctx) => {
                const r = records[ctx.dataIndex];
                return `预测类别：${LABEL_CN[r.label] || r.label}`;
              },
              label: (ctx) => `置信度: ${ctx.parsed.y.toFixed(1)}%`,
            },
          },
        },
        scales: {
          x: {
            title: { display: true, text: "时间（采样窗口）", color: "#64748b", font: { size: 12 } },
            ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 12, color: "#64748b" },
            grid: { color: "rgba(148, 163, 184, 0.25)" },
          },
          y: {
            min: 50,
            max: 100,
            title: { display: true, text: "置信度 (%)", color: "#64748b", font: { size: 12 } },
            ticks: { callback: (v) => v + "%", color: "#64748b" },
            grid: { color: "rgba(148, 163, 184, 0.25)" },
          },
        },
      },
    });
    canvas._chartInstance = chart;
    return chart;
  }

  /** Color strip of predicted labels over time (paper-friendly sequence view). */
  function renderLabelSequence(container, records) {
    if (!container || !records || !records.length) return;
    container.innerHTML = "";
    const row = document.createElement("div");
    row.className = "emotion-sequence";
    records.forEach((r) => {
      const cell = document.createElement("div");
      cell.className = "emotion-sequence-cell";
      cell.style.background = COLORS[r.label] || "#94a3b8";
      cell.title = `${r.t} · ${LABEL_CN[r.label] || r.label} · ${(r.confidence * 100).toFixed(0)}%`;
      row.appendChild(cell);
    });
    container.appendChild(row);
    const legend = document.createElement("div");
    legend.className = "emotion-sequence-legend";
    ["moved", "anger", "nervousness"].forEach((key) => {
      const item = document.createElement("span");
      item.innerHTML = `<i style="background:${COLORS[key]}"></i>${LABEL_CN[key]}`;
      legend.appendChild(item);
    });
    container.appendChild(legend);
  }

  function renderAll(root, records, options) {
    options = options || {};
    const prefix = options.prefix || "";
    renderProbabilityTimeline(
      root.querySelector(`#${prefix}chartProbTimeline`),
      records,
      options.probTitle || "CLDAE 三分类概率时序曲线"
    );
    renderEmotionDistribution(
      root.querySelector(`#${prefix}chartEmotionDist`),
      records,
      options.distTitle || "会话情绪类别分布"
    );
    renderConfidenceTimeline(
      root.querySelector(`#${prefix}chartConfidence`),
      records,
      options.confTitle || "识别置信度时序（点色=预测类别）"
    );
    renderLabelSequence(root.querySelector(`#${prefix}labelSequence`), records);
  }

  global.EmotionCharts = {
    COLORS,
    LABEL_CN,
    renderProbabilityTimeline,
    renderEmotionDistribution,
    renderConfidenceTimeline,
    renderLabelSequence,
    renderAll,
  };
})(window);
