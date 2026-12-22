import { defineConfig, globalIgnores } from "eslint/config";
import next from "@next/eslint-plugin-next";
import hooks from "eslint-plugin-react-hooks";
import typescript from "typescript-eslint";

export default defineConfig([
  ...typescript.configs.recommended,
  { files: ["src/**/*.{ts,tsx}"], ...next.configs["core-web-vitals"] },
  { files: ["src/**/*.{ts,tsx}"], ...hooks.configs.flat.recommended },
  globalIgnores([".next/**", "next-env.d.ts", "src/lib/api/schema.d.ts", "playwright-report/**", "test-results/**"]),
]);
