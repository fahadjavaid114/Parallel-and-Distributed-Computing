"use strict";

(() => {
  const data = window.BENCHMARK_DATA;
  const $ = id => document.getElementById(id);
  const sizes = [1000000, 10000000, 100000000], workers = [1, 2, 4, 8];
  const seriesColors = ["var(--s1)", "var(--s2)", "var(--s3)"];
  const fields = {
    speedup: {label: "Speedup (ratio)", format: n => n.toFixed(2) + "×",
      ref: p => p, reference: "Ideal linear speedup"},
    parallel_time_sec: {label: "Median parallel execution time (s)", format: n => n.toFixed(3) + " s"},
    efficiency: {label: "Efficiency (%)", format: n => (100 * n).toFixed(0) + "%",
      ref: () => .60, reference: "60% efficiency target"},
    cost_worker_sec: {label: "Worker cost (worker·s)", format: n => n.toFixed(3)},
    overhead_worker_sec: {label: "Overhead (worker·s)", format: n => n.toFixed(3)},
    serial_fraction: {label: "Fitted Amdahl serial fraction", format: n => n.toFixed(3)}
  };
  const fmt = (n, digits = 4) => n === null ? "N/A" : n.toFixed(digits);
  const int = n => n.toLocaleString("en-US");
  const sizeName = n => int(n) + " integers";
  function rowFor(size, worker) {
    return data.metrics.find(r => r.n === size && r.p === worker);
  }
  const selected = () => ({size: Number($("size").value), worker: Number($("workers").value)});
  function cell(value, head = false) {
    const c = document.createElement(head ? "th" : "td");
    if (head) c.scope = "row";
    c.textContent = value;
    return c;
  }
  function line(values, header = true) {
    const tr = document.createElement("tr");
    values.forEach((value, i) => tr.append(cell(value, header && i === 0)));
    return tr;
  }
  function renderSummary() {
    const {size, worker} = selected();
    const row = rowFor(size, worker);
    if (!row) return;
    $("time").textContent = fmt(row.parallel_time_sec, 4) + " s";
    $("baseline").textContent = "Serial baseline: " + fmt(row.serial_time_sec, 4) + " s";
    $("speedup").textContent = fmt(row.speedup, 2) + "×";
    $("efficiency").textContent = fmt(row.efficiency * 100, 1) + "%";
    $("efficiency-detail").textContent = row.efficiency >= .6 ? "Meets 60% target" : "Below 60% target";
    $("cost").textContent = fmt(row.cost_worker_sec, 4) + " worker·s";
    $("overhead").textContent = "Overhead: " + fmt(row.overhead_worker_sec, 4) + " worker·s";
    const rows = data.metrics.filter(r => r.n === size).sort((a, b) => a.p - b.p);
    const fastest = rows.reduce((a, b) => b.parallel_time_sec < a.parallel_time_sec ? b : a);
    const relation = row.parallel_time_sec < row.serial_time_sec ? "faster than" : "slower than or equal to";
    let insight = "For " + sizeName(size) + ", " + worker + " worker" + (worker === 1 ? "" : "s") +
      " ran " + relation + " the recorded serial median. The lowest measured parallel median for this input was " +
      fmt(fastest.parallel_time_sec, 4) + " s with " + fastest.p + " workers.";
    if (row.overhead_worker_sec < 0) insight += " Negative calculated overhead is retained; timing variability can produce this estimate.";
    $("insight").textContent = insight;
    $("selection-summary").textContent = "Selected " + sizeName(size) + ", " + worker + " workers. Speedup " + fmt(row.speedup, 2) +
      " times, efficiency " + fmt(row.efficiency * 100, 1) + " percent.";

    $("summary-body").replaceChildren(...rows.map(r => {
      const tr = line([r.p, fmt(r.serial_time_sec, 6), fmt(r.parallel_time_sec, 6),
        fmt(r.speedup, 4), fmt(r.efficiency * 100, 2) + "%",
        fmt(r.cost_worker_sec, 6), fmt(r.overhead_worker_sec, 6), fmt(r.serial_fraction)]);
      if (r.p === worker) tr.classList.add("selected");
      return tr;
    }));
    $("table-heading").textContent = "Measurement summary · n = " + int(size);
    $("raw-label").textContent = sizeName(size) + " · " + worker + " worker" + (worker === 1 ? "" : "s") + " versus independently timed serial baseline.";
    const raw = data.raw.filter(r => r.n === size);
    const findRun = (p, i) => raw.find(r => r.p === p && r.run === i).time_sec;
    $("raw-body").replaceChildren(...Array.from({length: 5}, (_, i) =>
      line([i + 1, fmt(findRun(0, i + 1), 6), fmt(findRun(worker, i + 1), 6)])));
    $("raw-foot").replaceChildren(line(["Median", fmt(row.serial_time_sec, 6), fmt(row.parallel_time_sec, 6)]));
  }

  const svgNS = "http://www.w3.org/2000/svg";
  function el(name, attrs = {}, text) {
    const item = document.createElementNS(svgNS, name);
    Object.entries(attrs).forEach(([key, value]) => item.setAttribute(key, String(value)));
    if (text !== undefined) item.textContent = text;
    return item;
  }
  function legendItem(key, color, reference = false) {
    const div = document.createElement("span");
    div.className = "legend-item";
    const swatch = document.createElement("span");
    swatch.className = "legend-line" + (reference ? " reference" : "");
    swatch.style.borderColor = color;
    swatch.setAttribute("aria-hidden", "true");
    div.append(swatch, document.createTextNode(key));
    return div;
  }
  function renderChart() {
    const {size, worker} = selected();
    const metric = $("measure").value, field = fields[metric];
    const shown = $("compare").checked ? sizes : [size];
    const groups = shown.map(n => ({n, values: workers.map(p => ({p, v: rowFor(n, p)[metric]}))}));
    const reference = field.ref ? workers.map(p => ({p, v: field.ref(p)})) : null;
    let values = groups.flatMap(g => g.values.map(r => r.v)).filter(v => v !== null);
    if (reference) values = values.concat(reference.map(r => r.v));
    let lo = Math.min(0, ...values), hi = Math.max(0, ...values);
    if (hi === lo) hi = lo + 1;
    const width = 800, height = 315, left = 92, right = 26, top = 20, bottom = 56;
    const w = width - left - right, h = height - top - bottom;
    const svg = el("svg", {viewBox: `0 0 ${width} ${height}`, role: "img", "aria-labelledby": "svg-title svg-desc"});
    svg.append(el("title", {id: "svg-title"}, field.label + " by worker count"),
      el("desc", {id: "svg-desc"}, "Measured results from the original recorded experiment for " +
        shown.map(n => sizeName(n)).join(", ") + ". Exact values are available in the summary table and metrics CSV."));
    const x = p => left + workers.indexOf(p) * w / (workers.length - 1);
    const y = v => top + (hi - v) * h / (hi - lo);
    for (let i = 0; i <= 4; i++) {
      const value = lo + (hi - lo) * i / 4;
      const cy = y(value);
      svg.append(el("line", {x1:left,y1:cy,x2:width-right,y2:cy,class:"grid"}),
        el("text", {x:left-12,y:cy+4,"text-anchor":"end","font-size":metric === "efficiency" ? 13 : 12}, field.format(value)));
    }
    svg.append(el("text",{x:left,y:13,"font-size":12},field.label));
    svg.append(el("line",{x1:x(worker),y1:top,x2:x(worker),y2:top+h,stroke:"var(--accent)","stroke-opacity":.38,"stroke-dasharray":"4 5"}));
    workers.forEach(p => {
      svg.append(el("line",{x1:x(p),y1:top+h,x2:x(p),y2:top+h+5,stroke:"var(--muted)"}),
        el("text",{x:x(p),y:top+h+21,"text-anchor":"middle","font-size":13},p));
    });
    svg.append(el("text",{x:left+w/2,y:height-6,"text-anchor":"middle",class:"axis-label"},"Worker processes"));
    function drawSeries(points, color, selectedSeries, dashed) {
      let path = "", continuing = false;
      points.forEach(({p, v}) => {
        if (v === null) { continuing = false; return; }
        path += (continuing ? " L" : " M") + x(p) + "," + y(v);
        continuing = true;
      });
      const attrs = {d:path,fill:"none",stroke:color,"stroke-width":selectedSeries?3:2.1,"stroke-linejoin":"round"};
      if (dashed) attrs["stroke-dasharray"]="6 5";
      svg.append(el("path",attrs));
      if (!dashed) points.forEach(({p,v}) => {
        if (v===null) return;
        const point = el("circle",{cx:x(p),cy:y(v),r:selectedSeries&&p===worker?6:3.7,fill:color,stroke:"var(--surface)","stroke-width":1.5});
        point.append(el("title",{},p+" worker"+(p===1?"":"s")+": "+field.format(v)));
        svg.append(point);
      });
    }
    if (reference) drawSeries(reference,"var(--ref)",false,true);
    groups.forEach(g=>drawSeries(g.values,seriesColors[sizes.indexOf(g.n)],g.n===size,false));
    $("chart").replaceChildren(svg);
    $("legend").replaceChildren(...groups.map(g=>legendItem("n = "+int(g.n),seriesColors[sizes.indexOf(g.n)])), ...(reference?[legendItem(field.reference,"var(--ref)",true)]:[]));
    $("chart-caption").textContent = metric==="serial_fraction"
      ? "The fitted fraction is undefined for one worker, so that point is omitted. A negative estimate may reflect timing variability."
      : "The vertical guide marks the selected worker count. Points show the original benchmark summary, not interpolation or new measurements.";
  }

  function redraw() { renderSummary(); renderChart(); }
  $("size").addEventListener("change", redraw);
  $("workers").addEventListener("change", redraw);
  $("measure").addEventListener("change", renderChart);
  $("compare").addEventListener("change", renderChart);
  redraw();
})();
