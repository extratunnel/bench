// SPDX-License-Identifier: AGPL-3.0-only
// SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
// Line protocol for the Python runner: one JSON {"text"} per line in, one JSON {"spans","ms"} per line out.
// Imports the production detector from cloud/src unchanged (Node 22.18+ loads .ts directly).
import { createInterface } from "node:readline";
import { detect } from "../../cloud/src/detect/index.ts";
const min = Number(process.env.ET_MIN_CONF || 0.6);
const mode = process.env.ET_MODE === "strict" ? "strict" : "smart";
detect("Warm up: Grace Okafor, grace@example.com, 4111 1111 1111 1111.", { minConfidence: min, mode });
const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of rl) {
  const { text } = JSON.parse(line);
  const t0 = performance.now();
  const ents = detect(text, { minConfidence: min, mode });
  const ms = performance.now() - t0;
  process.stdout.write(JSON.stringify({ spans: ents.map((e) => [e.start, e.end, e.type]), ms }) + "\n");
}
