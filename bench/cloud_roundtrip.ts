// SPDX-License-Identifier: AGPL-3.0-only
// SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
// Full ExtraTunnel Cloud pipeline on the industry set and the held-out sample: seal with the default policy, measure
// per-request latency, count labelled values that still reach the model, and check that sealed text and a model-style
// answer built from the stand-ins restore to the real values.
//     node bench/cloud_roundtrip.ts            -> bench/results/cloud_pipeline.json
import { readFileSync, writeFileSync } from "node:fs";
import { Sealer, Reidentifier } from "../cloud/src/redact/redact.ts";
import { detect } from "../cloud/src/detect/index.ts";
import { ruleFn, withMode, normalizePolicy } from "../cloud/src/policy.ts";
import { workspaceHmacKey } from "../cloud/src/crypto.ts";
import { b64 } from "../cloud/src/util.ts";

const HERE = new URL(".", import.meta.url).pathname;
const MASTER = b64(crypto.getRandomValues(new Uint8Array(32)));
const load = (f: string) => readFileSync(HERE + "data/" + f, "utf8").trim().split("\n").map((l) => JSON.parse(l));
const pct = (a: number[], p: number) => { const s = [...a].sort((x, y) => x - y); return +s[Math.min(s.length - 1, Math.floor((p / 100) * s.length))].toFixed(3); };
const DET = (process.env.ET_MODE === "strict" ? "strict" : "smart") as "smart" | "strict";
const alnum = (s: string) => s.replace(/[^\p{L}\p{N}]/gu, "").toLowerCase();

async function run(docs: any[], group: (d: any) => string, mode: string) {
  const policy = ruleFn(withMode(normalizePolicy({}), mode));
  const key = await workspaceHmacKey(MASTER, "bench");
  for (let i = 0; i < 30; i++) await new Sealer(key).seal(docs[i % docs.length].text, policy, { minConfidence: 0.6, mode: DET }); // warm up
  const out: Record<string, any> = {};
  const detMs: number[] = [], sealMs: number[] = [];
  for (const d of docs) {
    const g = group(d);
    const o = (out[g] ??= { docs: 0, values: 0, reach_model: 0, restore_exact: 0, restore_docs: 0, answer_values: 0, answer_restored: 0, _det: [], _seal: [] });
    let t0 = performance.now(); detect(d.text, { minConfidence: 0.6, mode: DET }); const dm = performance.now() - t0;
    const s = new Sealer(key);
    t0 = performance.now(); const r = await s.seal(d.text, policy, { minConfidence: 0.6, mode: DET }); const sm = performance.now() - t0;
    detMs.push(dm); sealMs.push(sm); o._det.push(dm); o._seal.push(sm); o.docs++;
    // a labelled value reaches the model when its letters and digits survive in the sealed text
    const sealedKey = alnum(r.text);
    for (const sp of d.spans) {
      const v = alnum(d.text.slice(sp.start, sp.end));
      if (v.length < 3) continue;
      o.values++;
      if (sealedKey.includes(v)) o.reach_model++;
    }
    const rev = r.items.filter((it: any) => it.replacement && (it.mode === "synthetic" || it.mode === "token"));
    const reid = new Reidentifier(s.sessionEntries());
    if (rev.length === r.items.filter((it: any) => it.replacement).length) {
      o.restore_docs++;
      if (reid.apply(r.text) === d.text) o.restore_exact++;
    }
    // a model-style answer that reuses each stand-in in a new sentence, in upper case and inside JSON
    for (const it of rev) {
      const real = d.text.slice(it.start, it.end), rep = it.replacement as string;
      const answer = `Sure. I have updated the record for ${rep}. ${JSON.stringify({ value: rep })} NOTE: ${rep.toUpperCase()} confirmed.`;
      const back = reid.apply(answer);
      o.answer_values++;
      if (back.includes(real) && back.includes(JSON.stringify({ value: real }).slice(1, -1))) o.answer_restored++;
    }
  }
  for (const o of Object.values(out)) {
    o.reach_model_pct = +(100 * o.reach_model / Math.max(1, o.values)).toFixed(2);
    o.restore_exact_pct = +(100 * o.restore_exact / Math.max(1, o.restore_docs)).toFixed(2);
    o.answer_restored_pct = +(100 * o.answer_restored / Math.max(1, o.answer_values)).toFixed(2);
    o.detect_ms = { p50: pct(o._det, 50), p95: pct(o._det, 95) };
    o.seal_ms = { p50: pct(o._seal, 50), p95: pct(o._seal, 95) };
    delete o._det; delete o._seal;
  }
  return { groups: out, detect_ms: { p50: pct(detMs, 50), p95: pct(detMs, 95), p99: pct(detMs, 99) }, seal_ms: { p50: pct(sealMs, 50), p95: pct(sealMs, 95), p99: pct(sealMs, 99) } };
}

const industry = load("industry_heldout.jsonl"), sample = load("heldout_sample.jsonl");
const res: any = { generated: new Date().toISOString(), node: process.version, policy: `default policy, min confidence 0.6, detection ${DET}`, runs: {} };
for (const mode of ["synthetic", "token"]) {
  res.runs[mode] = { industry: await run(industry, (d) => d.industry, mode), heldout_sample: await run(sample, (d) => d.dataset, mode) };
}
writeFileSync(HERE + (DET === "strict" ? "results/cloud_pipeline_strict.json" : "results/cloud_pipeline.json"), JSON.stringify(res, null, 1));
const s = res.runs.synthetic;
for (const [k, v] of Object.entries<any>({ ...s.industry.groups, ...s.heldout_sample.groups }))
  console.log(k.padEnd(16), `reach ${v.reach_model_pct}%`.padEnd(14), `restore ${v.restore_exact_pct}% of ${v.restore_docs}`.padEnd(24), `answer ${v.answer_restored_pct}%`.padEnd(14), `seal p50 ${v.seal_ms.p50}ms p95 ${v.seal_ms.p95}ms`);
console.log("all industry seal", s.industry.seal_ms, "detect", s.industry.detect_ms);
