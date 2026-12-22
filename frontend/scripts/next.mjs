import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const command = process.argv[2];
if (!["dev", "build", "start"].includes(command)) throw new Error("Expected dev, build, or start.");
const binary = fileURLToPath(new URL("../node_modules/next/dist/bin/next", import.meta.url));
const args = command === "build" ? [] : ["--hostname", "127.0.0.1", "--port", "3000"];
const child = spawn(process.execPath, [binary, command, ...args], {
  env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" },
  stdio: "inherit",
});
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => child.kill(signal));
}
child.on("exit", (code) => { process.exitCode = code ?? 1; });
