/* Local replay of the Python benchmark contract, no network or dependencies. */
"use strict";

globalThis.SunSlot = (() => {
  const capacity = 12;
  const costs = [0, 1, 3];
  const policies = ["q", "reserve", "frugal", "greedy", "oracle"];
  const header = "slot,harvest,urgent,noisy,amplitude,spectrum,label";
  const integer = (x, min, max) => Number.isInteger(x) && x >= min && x <= max;

  function validate(day) {
    if (!Array.isArray(day) || day.length !== 24) throw new RangeError("24 rows");
    day.forEach((row, i) => {
      const [slot, harvest, urgent, noisy, x, y, label] = row;
      if (row.length !== 7 || slot !== i || !integer(harvest, 0, 255)
        || ![urgent, noisy, label].every(v => integer(v, 0, 1))
        || ![x, y].every(v => integer(v, -127, 127))) {
        throw new RangeError("row " + (i + 2));
      }
    });
    return day;
  }

  function parseCSV(text) {
    const [first, ...rows] = text.replace(/^\uFEFF/, "").trimEnd().split(/\r?\n/);
    if (first !== header) throw new Error("header");
    return validate(rows.map(line => line.split(",").map(token =>
      /^-?\d+$/.test(token.trim()) ? Number(token) : NaN)));
  }

  function utilities(row, models) {
    const [, , urgent, noisy, x, y, label] = row;
    const [b0, a0] = models.tiny;
    const [b1, a1, spectrum, cross] = models.full;
    const weight = urgent ? 4 : 1;
    const reward = value => Number(value >= 0) === label ? weight : -weight;
    return [0, reward(32 * b0 + a0 * x),
      reward(32 * b1 + (a1 + cross * noisy) * x + spectrum * y)];
  }

  function plan(day, payoffs) {
    let next = Array(capacity + 1).fill(0);
    const table = [];
    for (let i = 23; i >= 0; i--) {
      const harvest = day[i][1];
      const best = [];
      table[i] = [];
      for (let b = 0; b <= capacity; b++) {
        let value = next[b], choice = 0;
        for (const a of [1, 2]) {
          if (costs[a] > b) continue;
          const candidate = payoffs[i][a] + next[b - costs[a]];
          if (candidate > value) {
            value = candidate;
            choice = a;
          }
        }
        best.push(value);
        table[i].push(choice);
      }
      next = best.map((_, b) => best[Math.min(capacity, b + harvest)]);
    }
    return table;
  }

  function choose(name, slot, charge, urgent, noisy, decisions) {
    const tiny = charge > 0 ? 1 : 0;
    const greedy = charge >= 3 ? 2 : tiny;
    if (name === "greedy") return greedy;
    if (name === "frugal") return tiny;
    if (name === "reserve") {
      if (urgent) return noisy ? greedy : tiny;
      if (charge <= 3) return 0;
      if (noisy) return charge >= 9 ? 2 : 0;
      return 1;
    }
    return Number(decisions[(slot * 13 + charge) * 4 + urgent * 2 + noisy]);
  }

  function compare(day, start, bundle) {
    validate(day);
    if (!integer(start, 0, capacity)) throw new RangeError("charge");
    const scores = day.map(row => utilities(row, bundle.models));
    const oracle = plan(day, scores);
    const runs = {};
    for (const name of policies) {
      let charge = start, score = 0, energy = 0, served = 0, errors = 0;
      const steps = day.map(([slot, harvest, urgent, noisy]) => {
        const supply = charge + harvest;
        const before = Math.min(capacity, supply);
        const action = name === "oracle" ? oracle[slot][before]
          : choose(name, slot, before, urgent, noisy, bundle.decisions);
        if (!integer(action, 0, 2) || costs[action] > before) throw new Error("decision");
        const reward = scores[slot][action];
        charge = before - costs[action];
        score += reward;
        energy += costs[action];
        served += Number(action !== 0);
        errors += Number(reward < 0);
        return {slot, harvest, urgent, noisy, before, action, reward, remaining: charge,
          spill: supply - before};
      });
      runs[name] = {steps, score, energy, served, errors};
    }
    return runs;
  }

  function toCSV(runs) {
    const rows = ["policy,slot,battery,action,reward,remaining,spill"];
    for (const name of ["greedy", "frugal", "reserve", "q", "oracle"]) {
      for (const s of runs[name].steps) {
        rows.push([name, s.slot, s.before, ["SLEEP", "TINY", "FULL"][s.action],
          s.reward, s.remaining, s.spill].join(","));
      }
    }
    return rows.join("\n") + "\n";
  }

  return {compare, parseCSV, toCSV, policies, costs, header};
})();
