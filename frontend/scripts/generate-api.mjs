import { execFileSync } from "node:child_process";
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const root = fileURLToPath(new URL("../../", import.meta.url));
const interpreter = process.env.ALPHASCOPE_PYTHON ??
  fileURLToPath(new URL(process.platform === "win32" ? "../../.venv/Scripts/python.exe" : "../../.venv/bin/python", import.meta.url));
const path = process.argv[2];
const source = path ? await readFile(path, "utf8") : execFileSync(interpreter, [
  "-B", "-c",
  "import json; from financial_research_agent.api.app import create_app; print(json.dumps(create_app().openapi()))",
], { cwd: root, encoding: "utf8" });
const schema = JSON.parse(source);

// Promote the backend's SSE JSON Schema extension into ordinary generated model types.
const extension = schema.paths["/api/runs/{run_id}/events"].get.responses["200"]
  .content["text/event-stream"]["x-event-data-schema"];
const { $defs: definitions, ...event } = extension;
const normalize = (value) => JSON.parse(JSON.stringify(value).replaceAll("#/$defs/", "#/components/schemas/"));
for (const [name, definition] of Object.entries(definitions)) {
  schema.components.schemas[name] ??= normalize(definition);
}
schema.components.schemas.ActivityEvent = normalize(event);
const types = astToString(await openapiTS(schema));
await writeFile(new URL("../src/lib/api/schema.d.ts", import.meta.url), types);
