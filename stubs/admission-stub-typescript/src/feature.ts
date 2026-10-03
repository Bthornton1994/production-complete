// Your AI feature: one input from your product in, one validated Result out.
//
// Run:   npm start -- samples/<file>
// Test:  npm test
//
// Change the signature of run() if that makes testing easier.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import type { Result } from "./schema.ts";

/** Thrown when the model's output cannot be turned into a valid Result. Rename or extend it. */
export class FeatureError extends Error {
  override name = "FeatureError";
}

export async function run(input: string): Promise<Result> {
  // TODO: call your model, validate against Result, retry once, then throw FeatureError.
  throw new Error("not implemented");
}

async function main(): Promise<void> {
  const path = process.argv[2];
  if (!path) {
    console.error("usage: npm start -- <path-to-sample>");
    process.exit(2);
  }
  try {
    const result = await run(readFileSync(path, "utf8"));
    console.log(JSON.stringify(result, null, 2));
  } catch (e) {
    if (e instanceof FeatureError) {
      console.log(JSON.stringify({ error: e.name, detail: e.message }));
      process.exit(1);
    }
    throw e;
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  await main();
}
