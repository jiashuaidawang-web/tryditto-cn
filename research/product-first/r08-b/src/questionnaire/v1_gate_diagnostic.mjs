// Diagnostic copy of the V1 first-reason gate in research/product-first/r08/smoke.mjs.
// Used only to show the frozen behavior. V2 does not call this for its decisions.
// The Python runner checks this copy against the stored 20 V1 gate results.

import {readFileSync} from "node:fs";

const payload = JSON.parse(readFileSync(0, "utf8"));
const asOf = payload.asOf;

function ageOf(birthday) {
  const d = asOf.split("-").map(Number);
  const b = birthday.split("-").map(Number);
  return d[0] - b[0] - (d[1] < b[1] || (d[1] === b[1] && d[2] < b[2]) ? 1 : 0);
}

function target(a, b) {
  return a.answers.expectedGender.includes("Everyone")
    || a.answers.expectedGender.includes(({Man: "Men", Woman: "Women", Nonbinary: "Nonbinary"})[b.answers.gender]);
}

function gate(a, b) {
  if (ageOf(a.answers.birthday) < 18 || ageOf(b.answers.birthday) < 18) return "UNDERAGE";
  if ([a, b].some((u) => u.context.consent !== "GRANTED" || !u.context.active)) return "CONSENT";
  if (a.context.blocked.includes(b.id) || b.context.blocked.includes(a.id)) return "BLOCKED";
  if (!target(a, b) || !target(b, a)) return "TARGET";
  for (const [x, y] of [[a, b], [b, a]]) {
    if (x.context.confirmedNoSmoking) {
      if (y.context.smoking === true) return "BOUNDARY";
      if (y.context.smoking !== false) return "NEED_CLARIFICATION";
    }
  }
  const x = a.answers.relationshipLooking.filter((g) => g !== "Not sure yet");
  const y = b.answers.relationshipLooking.filter((g) => g !== "Not sure yet");
  if (!x.length || !y.length) return "NEED_CLARIFICATION";
  if (!x.some((g) => y.includes(g))) return "INTENT_MISMATCH";
  return "ELIGIBLE";
}

function v1OptionMisses(user, options) {
  const bad = [];
  for (const [k, v] of Object.entries(user.answers)) {
    if (Array.isArray(options[k]) && (Array.isArray(v) ? v : [v]).some((x) => !options[k].includes(x))) bad.push(k);
  }
  return bad;
}

const out = {
  pairs: payload.pairs.map((pair) => ({
    id: pair.id,
    ab: gate(pair.a, pair.b),
    ba: gate(pair.b, pair.a),
  })),
  optionMisses: payload.optionProbes.map((probe) => ({
    id: probe.id,
    bad: v1OptionMisses(probe.user, payload.options),
  })),
};
process.stdout.write(JSON.stringify(out));
