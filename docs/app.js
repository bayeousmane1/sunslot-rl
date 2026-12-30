"use strict";

const $ = id => document.getElementById(id);
const {policies, compare, toCSV, parseCSV} = SunSlot;
const {traces, report} = SunSlotData;
const locale = {
  kicker: ["Simulation · Q-learning", "Simulation · Q-learning"],
  pageTitle: ["SunSlot RL · Capteur solaire sur 24 heures", "SunSlot RL · 24 hours on a solar sensor"],
  description: [
    "Compare les décisions du Q-learning et de trois stratégies de référence sur 24 heures avec un capteur solaire. Importe une journée au format CSV.",
    "Compare Q-learning and three baseline policies on a solar sensor over 24 hours. Import a day of readings as CSV."
  ],
  title: ["24 heures sur batterie solaire", "24 hours on a solar battery"],
  lead: ["Utiliser le modèle le plus précis ou garder de l’énergie pour une urgence ?", "Run the most accurate model now or save energy for an urgent event?"],
  upload: ["Importer un CSV", "Import CSV"], download: ["Exporter ↓", "Export CSV ↓"],
  scenario: ["Scénario", "Scenario"], sample: ["Journée", "Sample day"],
  mixed: ["Variable", "Mixed sun"], overcast: ["Couvert", "Overcast"],
  "night-shift": ["Urgences de nuit", "Night shift"],
  battery: ["Charge initiale", "Initial charge"], reset: ["Réinitialiser", "Reset"],
  flow: ["Charge restante", "Remaining charge"], policy: ["Stratégie", "Policy"],
  sun: ["Apport solaire", "Solar input"], sleep: ["Veille", "Sleep"],
  tiny: ["Petit modèle", "Tiny model"], full: ["Modèle complet", "Full model"],
  tip: ["Choisis une heure sur le graphique", "Select an hour on the chart"],
  score: ["Score de la journée", "Daily score"], covered: ["Traités", "Served"],
  mistakes: ["Erreurs", "Errors"], used: ["Énergie utilisée", "Energy used"],
  reference: ["Fichiers de référence", "Reference files"],
  inputTrace: ["Jour 1 variable · CSV ↓", "Mixed sun day 1 · CSV ↓"],
  weights: ["Modèles et stratégie · JSON ↓", "Models and policy · JSON ↓"],
  header: ["En-tête C99 ↓", "C99 header ↓"],
  bench: ["Résultats de l’évaluation", "Benchmark results"],
  compare: ["Gain moyen du Q-learning sur la règle de réserve, en points par jour.", "Mean gain of Q-learning over the reserve rule in points per day."],
  interval: ["Intervalles à 95 % par bootstrap sur les journées appariées. Charge initiale fixe de 2 unités. Ces résultats sont indépendants des réglages de la démo.", "95% paired bootstrap intervals over days for one trained agent. Initial charge is fixed at 2 units. These results do not depend on the replay controls."],
  how: ["Comprendre la simulation et importer une journée", "How the simulation works and how to import a day"],
  rules: ["Chaque heure apporte une mesure à classer. La veille ne coûte rien. Le petit modèle consomme 1 unité et le modèle complet 3. Une bonne réponse vaut +1 point, une erreur −1 et la veille 0. Le poids d’une urgence est multiplié par quatre. Les courbes indiquent la charge après chaque décision.", "One event arrives every hour. Sleep is free. The tiny model consumes 1 unit and the full model 3. Correct decisions earn +1, mistakes −1 and sleep 0. Urgent events carry four times the weight. Lines show charge after each decision."],
  limits: ["L’agent a appris sur 2 048 journées synthétiques. Réserve protège trois unités pour les urgences. Économe utilise le petit modèle et Intensif lance le modèle le plus cher possible. Seul l’oracle connaît la météo future et les bonnes réponses. Les unités d’énergie sont simulées.", "The agent learned from 2,048 synthetic days. Reserve protects three units for urgent events. Frugal always tries the tiny model and Greedy uses the most expensive feasible option. Only the oracle knows future weather and correct labels. Energy units are simulated."],
  privacy: ["Le CSV reste dans ton navigateur. Fournis 24 lignes de nombres entiers à partir de 06 h, sans guillemets, avec les mêmes colonnes que dans l’exemple. La première ligne contient les noms de colonnes. Taille maximale de 64 Kio.", "Your CSV stays in this browser. Use 24 rows of unquoted integers starting at 06:00, with the same header and columns as the example. Maximum size 64 KiB."],
  example: ["Voir le CSV d’exemple ↗", "See the example CSV ↗"],
  questions: ["Questions ↗", "Q&A ↗"], source: ["Méthode et code ↗", "Methods and code ↗"],
  q: ["Q-learning", "Q-learning"], reserve: ["Réserve", "Reserve"],
  greedy: ["Intensif", "Greedy"], frugal: ["Économe", "Frugal"], oracle: ["Oracle¹", "Oracle¹"],
  ceiling: ["¹ L’oracle connaît le futur.", "¹ Oracle knows the future."],
  day: ["Jour", "Day"], night: ["Nuit", "Night"], play: ["Lire ▶", "Play ▶"], pause: ["Pause", "Pause"],
  normal: ["Ordinaire", "Routine"], urgent: ["Urgent", "Urgent"], clear: ["signal clair", "clear signal"],
  noisy: ["signal bruité", "noisy signal"], stored: ["charge", "charge"], solar: ["soleil", "solar"],
  versus: ["face à", "vs"], perCase: ["jours par scénario", "days per scenario"],
  bad: ["CSV invalide. Consulte le format d’exemple en bas de page.", "Invalid CSV. See the example format below."],
  imported: ["CSV local chargé. Choisis un scénario pour revenir aux exemples.", "Local CSV loaded. Choose a scenario to return to the examples."],
  spill: ["perte", "spill"]
};

let lang = new URLSearchParams(location.search).get("lang") === "en" ? 1 : 0;
let scenario = "mixed", day = 0, index = 10, selected = "q", custom = null;
let runs, timer, error = false;
const t = key => locale[key][lang];
const signed = n => (n > 0 ? "+" : "") + n;
const clock = i => String((i + 6) % 24).padStart(2, "0");
const actionName = a => t(["sleep", "tiny", "full"][a]);
const baseline = () => selected === "reserve" ? "q" : "reserve";
const print = (id, value) => { $(id).textContent = value; };

function translate() {
  document.documentElement.lang = lang ? "en" : "fr";
  document.title = t("pageTitle");
  document.querySelector('meta[name="description"]').content = t("description");
  print("lang", lang ? "FR" : "EN");
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t);
  $("policy").replaceChildren(...policies.map(k => new Option(t(k), k)));
  print("count", report.test_days + " " + t("perCase"));
  const fmt = n => n.toLocaleString(lang ? "en" : "fr", {minimumFractionDigits:2, maximumFractionDigits:2});
  $("numbers").innerHTML = Object.entries(report.scenarios).map(([key, r]) => {
    const {delta, low, high} = r.q_minus_reserve;
    return `<article>${t(key)}<strong>${delta > 0 ? "+" : ""}${fmt(delta)} pts</strong>
      <small>[${fmt(low)} – ${fmt(high)}]</small></article>`;
  }).join("");
  refresh();
}

function chart() {
  const box = $("plot"), w = box.clientWidth, h = box.clientHeight;
  const left = 28, right = w - 5, gap = (right - left) / 24;
  const top = 27, bottom = h - 29;
  const main = runs[selected].steps, reference = runs[baseline()].steps;
  const maximum = Math.max(12, ...main.map(s => s.harvest));
  const size = Math.ceil(maximum / 4) * 4;
  const x = i => left + (i + 0.5) * gap;
  const y = value => bottom - value * (bottom - top) / size;
  const points = steps => steps.map((s, i) => x(i) + "," + y(s.remaining)).join(" ");
  const label = (cx, cy, s, color = "#53657d") =>
    `<text x="${cx}" y="${cy}" font-size="11" fill="${color}" text-anchor="middle">${s}</text>`;
  const half = left + gap * 12;
  let svg = `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">
    <defs><linearGradient id="tint" x1="0" x2="0" y1="0" y2="1">
      <stop stop-color="#4566fa" stop-opacity=".18"/><stop offset="1" stop-color="#4566fa" stop-opacity=".02"/>
    </linearGradient></defs>
    <rect x="${left}" y="3" width="${gap*12}" height="${bottom-3}" rx="7" fill="#fffbf2"/>
    <rect x="${half}" y="3" width="${gap*12}" height="${bottom-3}" rx="7" fill="#f3f6fb"/>
    ${label(left + gap*6, 18, "☀  " + t("day"), "#95600c")}
    ${label(half + gap*6, 18, "☾  " + t("night"))}`;
  for (let n = 0; n <= size; n += size/4) {
    svg += label(12, y(n)+4, n) + `<path d="M${left} ${y(n)}H${right}" stroke="#dce3ed" stroke-dasharray="3 3"/>`;
  }
  for (const [i, step] of main.entries()) {
    if (i % (w > 520 ? 3 : 4) === 0) svg += label(x(i), h-9, clock(i) + "h");
    svg += `<rect x="${x(i)-gap*.31}" y="${y(step.harvest)}" width="${gap*.62}" height="${bottom-y(step.harvest)}" fill="#ffbd50" rx="3"/>`;
  }
  const cx = x(index), cy = y(main[index].remaining);
  svg += `<polygon points="${x(0)},${bottom} ${points(main)} ${x(23)},${bottom}" fill="url(#tint)"/>
    <polyline points="${points(reference)}" fill="none" stroke="#74839a" stroke-width="2" stroke-dasharray="5 5"/>
    <polyline points="${points(main)}" fill="none" stroke="#284ff1" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
    <path d="M${cx} ${top}V${bottom}" stroke="#152945" stroke-dasharray="4 3"/>
    <circle cx="${cx}" cy="${cy}" r="6" stroke="#fff" stroke-width="2.5" fill="#284ff1"/></svg>`;
  box.innerHTML = svg;
  box.setAttribute("aria-label", t("flow") + " · " + t(selected) + " · " +
    main.map((s,i) => clock(i) + "h " + s.remaining).join(", "));
}

function inspect(i) {
  index = i;
  const s = runs[selected].steps[index];
  print("hour", clock(i) + ":00");
  print("phase", t(i < 12 ? "day" : "night"));
  print("decision", actionName(s.action) + " · " + signed(s.reward) + (Math.abs(s.reward) === 1 ? " pt" : " pts"));
  print("reason", [t(s.urgent ? "urgent" : "normal"), t(s.noisy ? "noisy" : "clear"),
    t("solar") + " +" + s.harvest, t("stored") + " " + s.before + " → " + s.remaining,
    ...(s.spill ? [t("spill") + " " + s.spill] : [])].join(" · "));
  [...$("slots").children].forEach((el,j) => el.setAttribute("aria-pressed", i === j));
  chart();
}

function rank() {
  const values = policies.map(key => runs[key].score);
  const low = Math.min(0, ...values), high = Math.max(1, ...values);
  const pct = n => 100 * n / (high-low);
  for (const button of $("ranking").children) {
    const key = button.dataset.id, score = runs[key].score;
    button.setAttribute("aria-pressed", key === selected);
    button.innerHTML = `<span>${t(key)}</span><span class="track">
      <i style="left:${pct(Math.min(0, score)-low)}%;width:${pct(Math.abs(score))}%"></i>
      </span><b>${score}</b>`;
  }
  const result = runs[selected], delta = result.score - runs[baseline()].score;
  print("score", result.score);
  print("delta", signed(delta) + " pts " + t("versus") + " " + t(baseline()));
  $("delta").style.color = delta >= 0 ? "var(--green)" : "#a33823";
  print("served", result.served + " / 24");
  print("errors", result.errors);
  print("energy", result.energy);
}

function refresh() {
  const days = traces[scenario];
  runs = compare(custom || days[day], Number($("battery").value), SunSlotData);
  $("policy").value = selected;
  print("notice", error ? t("bad") : custom ? t("imported") : "");
  for (const button of $("weather").children) {
    button.setAttribute("aria-pressed", !custom && button.dataset.case === scenario);
  }
  print("day", custom ? "CSV" : (day + 1) + " / " + days.length);
  $("previous").disabled = $("next").disabled = Boolean(custom);
  print("charge", $("battery").value + " / 12");
  print("active", t(selected));
  print("ref", t(baseline()));
  print("play", t(timer ? "pause" : "play"));
  [...$("slots").children].forEach((button, i) => {
    const s = runs[selected].steps[i];
    button.className = "a" + s.action;
    button.title = clock(i) + ":00 · " + actionName(s.action) + " · " + signed(s.reward);
    button.setAttribute("aria-label", button.title);
  });
  rank();
  inspect(index);
}

function stop() {
  clearInterval(timer);
  timer = null;
  print("play", t("play"));
}

for (const key of policies) {
  const button = document.createElement("button");
  button.className = "rank";
  button.dataset.id = key;
  button.onclick = () => { selected = key; refresh(); };
  $("ranking").append(button);
}
for (let i=0; i<24; i++) {
  const button = document.createElement("button");
  button.onclick = () => { stop(); inspect(i); };
  $("slots").append(button);
}
for (const button of $("weather").children) {
  button.onclick = () => { scenario = button.dataset.case; custom = null; error = false; refresh(); };
}
$("lang").onclick = () => { lang = 1 - lang; translate(); };
$("battery").oninput = refresh;
$("policy").onchange = e => { selected = e.target.value; refresh(); };
for (const [key, increment] of [["next",1],["previous",-1]]) {
  $(key).onclick = () => { const n = traces[scenario].length; day = (day + increment + n) % n; refresh(); };
}
$("reset").onclick = () => {
  stop();
  scenario = "mixed"; day = 0; index = 10; selected = "q"; custom = null; error = false;
  $("battery").value = 2;
  refresh();
};
$("plot").onclick = e => {
  stop();
  const rect = $("plot").getBoundingClientRect();
  inspect(Math.max(0, Math.min(23, Math.floor(24 * (e.clientX-rect.left-28)/(rect.width-33)))));
};
$("play").onclick = () => {
  if (timer) return stop();
  if (index === 23) inspect(0);
  print("play", t("pause"));
  timer = setInterval(() => { inspect(index + 1); if (index === 23) stop(); }, 900);
};
$("import").onclick = () => $("upload").click();
$("upload").onchange = async e => {
  const file = e.target.files[0];
  if (!file) return;
  stop();
  try {
    if (file.size > 65536) throw new RangeError();
    custom = parseCSV(await file.text());
    error = false;
  } catch {
    error = true;
  }
  e.target.value = "";
  refresh();
};
$("download").onclick = () => {
  const link = document.createElement("a");
  link.download = "sunslot-decisions.csv";
  link.href = URL.createObjectURL(new Blob([toCSV(runs)], {type:"text/csv"}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
};
translate();
new ResizeObserver(chart).observe($("plot"));
