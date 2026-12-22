import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(tmpdir());
const controls = mkdtempSync(join(root, "alphascope-browser-"));
try {
  const runner = fileURLToPath(new URL("../node_modules/@playwright/test/cli.js", import.meta.url));
  const result = spawnSync(process.execPath, [runner, "test", ...process.argv.slice(2)], {
    env: { ...process.env, ALPHASCOPE_FIXTURE_CONTROLS: controls },
    stdio: "inherit",
  });
  process.exitCode = result.status ?? 1;
} finally {
  if (dirname(controls) === root && basename(controls).startsWith("alphascope-browser-")) {
    rmSync(controls, { recursive: true, force: true, maxRetries: 3 });
  }
}
