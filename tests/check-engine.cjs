"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
require("../docs/engine.js");
require("../docs/lab-data.js");
const {compare, parseCSV, toCSV} = globalThis.SunSlot;
const demo = globalThis.SunSlotData;
const example = fs.readFileSync("examples/day.csv", "utf8");
const trace = parseCSV(example);
assert.deepEqual(parseCSV("\uFEFF" + example.replaceAll("\n", "\r\n")), trace);
for (const bad of [example.replace("slot", "hour"), example + "8\n",
                   example.replace("\n0,", "\n,"), example.replace("\n0,", "\n1,")]) {
  assert.throws(() => parseCSV(bad));
}
for (const k of [NaN, 0.1, -1, 13]) assert.throws(() => compare(trace, k, demo));
assert.equal(toCSV(compare(trace, 2, demo)).trim().split("\n").length, 121);
const results = [];
for (const days of Object.values(demo.traces)) {
  for (const day of days) {
    for (let b = 0; b <= 12; ++b) {
      const runs = compare(day, b, demo);
      for (const name of ["greedy", "frugal", "reserve", "q", "oracle"]) {
        results.push(runs[name].steps.map(s => [s.action, s.reward, s.remaining]));
      }
    }
  }
}
process.stdout.write(JSON.stringify(results));
