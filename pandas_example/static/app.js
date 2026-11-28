const get = (id) => document.getElementById(id);
const form = get('controls');
const events = get('events');
const charts = get('charts');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const clientIds = [1, 2, 3];
const svgNS = 'http://www.w3.org/2000/svg';
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, reducedMotion.matches ? 0 : ms));

function log(event, message) {
  const li = document.createElement('li');
  li.dataset.type = event.type;
  li.textContent = `P${event.round} · ${message}`;
  events.prepend(li);
}

function animatePacket(node, returning = false) {
  if (reducedMotion.matches) return Promise.resolve();
  const circle = document.createElementNS(svgNS, 'circle');
  circle.setAttribute('r', '5');
  circle.setAttribute('fill', returning ? 'var(--reply)' : 'var(--query)');
  get('packets').append(circle);
  const path = get(`link${node}`);
  const length = path.getTotalLength();
  const start = performance.now();
  return new Promise((resolve) => {
    function draw(now) {
      const t = Math.min(1, (now - start) / 440);
      const point = path.getPointAtLength(length * (returning ? 1 - t : t));
      circle.setAttribute('cx', point.x);
      circle.setAttribute('cy', point.y);
      if (t < 1) requestAnimationFrame(draw);
      else { circle.remove(); resolve(); }
    }
    requestAnimationFrame(draw);
  });
}

function setNode(node, state, text) {
  const element = get(`node${node}`);
  element.classList.remove('active', 'done');
  if (state) element.classList.add(state);
  element.querySelector('small').textContent = text;
  get(`link${node}`).classList.toggle('active', Boolean(state));
}

function renderCharts(event, edges) {
  charts.replaceChildren();
  const maximum = Math.max(1, ...Object.values(event.histograms).flat());
  for (const [feature, title] of Object.entries({ SepalLengthCm: 'Panjang sepal', SepalWidthCm: 'Lebar sepal' })) {
    const chart = document.createElement('section');
    chart.className = 'chart';
    const heading = document.createElement('h3');
    heading.textContent = title;
    const bars = document.createElement('div');
    bars.className = 'bars';
    const ticks = document.createElement('div');
    ticks.className = 'ticks';
    event.histograms[feature].forEach((count, i) => {
      const bin = document.createElement('div');
      bin.className = 'bin';
      bin.title = `[${edges[i].toFixed(2)}, ${edges[i + 1].toFixed(2)}${i === edges.length - 2 ? ']' : ')'} cm: ${count} baris`;
      const value = document.createElement('span');
      value.textContent = count;
      const bar = document.createElement('div');
      bar.className = 'bar';
      bar.style.height = `${(count / maximum) * 80}%`;
      bin.append(value, bar);
      bars.append(bin);
      const tick = document.createElement('span');
      tick.textContent = edges[i].toFixed(1);
      ticks.append(tick);
    });
    chart.append(heading, bars, ticks);
    charts.append(chart);
  }
  get('rows').textContent = `${event.rows} baris`;
  get('summary').textContent = `Putaran ${event.round} · Batas bawah interval (cm); interval terakhir berakhir di 10 cm.`;
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (get('start').disabled) return;
  const params = new URLSearchParams({ rounds: get('rounds').value, clients: get('clients').value });
  for (const field of form.querySelectorAll('button, select')) field.disabled = true;
  events.replaceChildren();
  charts.replaceChildren();
  get('rows').textContent = '— baris';
  get('round').textContent = 'Putaran —';
  get('server-state').textContent = 'Menunggu';
  get('summary').textContent = 'Hasil agregasi muncul setelah klien mengirim balasan.';
  clientIds.forEach((id) => setNode(id, '', `Partisi ${id}`));
  get('status').textContent = 'Memuat Iris dan menjalankan kueri…';
  try {
    const response = await fetch(`/api/run?${params}`, { method: 'POST' });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    get('status').textContent = 'Memutar ulang alur pesan…';
    for (const event of result.events) {
      if (event.type === 'query') {
        get('round').textContent = `Putaran ${event.round}/${result.rounds}`;
        get('server-state').textContent = 'Mengirim kueri';
        for (const id of clientIds) {
          const selected = event.nodes.includes(id);
          setNode(id, selected ? 'active' : '', selected ? 'Menerima kueri' : 'Tidak dipilih');
        }
        log(event, `Server → ${event.nodes.map((id) => `Klien ${id}`).join(', ')}: kueri histogram`);
        await Promise.all(event.nodes.map((id) => animatePacket(id)));
      } else if (event.type === 'reply') {
        get('server-state').textContent = 'Menerima balasan';
        setNode(event.node, 'active', 'Mengirim histogram');
        log(event, `Klien ${event.node} → Server: histogram ${event.rows} baris`);
        await animatePacket(event.node, true);
        setNode(event.node, 'done', `${event.rows} baris diringkas`);
      } else if (event.type === 'aggregate') {
        get('server-state').textContent = 'Agregasi selesai';
        log(event, `Server menggabungkan histogram dari ${event.rows} baris`);
        renderCharts(event, result.edges);
        await delay(650);
      }
    }
    get('status').textContent = 'Simulasi selesai';
  } catch (error) {
    get('status').textContent = error.message || 'Simulasi gagal.';
  } finally {
    for (const field of form.querySelectorAll('button, select')) field.disabled = false;
  }
});
