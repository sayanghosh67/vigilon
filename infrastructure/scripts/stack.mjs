import { randomBytes } from "node:crypto";
import {
  chmodSync,
  copyFileSync,
  existsSync,
  readFileSync,
  writeFileSync,
} from "node:fs";
import { resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

process.chdir(fileURLToPath(new URL("../../", import.meta.url)));

function run(command, args, env = process.env) {
  const child = spawnSync(command, args, { env, stdio: "inherit" });
  if (child.error?.code === "ENOENT") {
    throw new Error(
      `${command} was not found. Install it and ensure it is on PATH.`,
    );
  }
  if (child.error) throw child.error;
  if (child.status !== 0) process.exit(child.status ?? 1);
}

const action = process.argv[2];
try {
  if (action === "down") {
    run("docker", ["compose", "--profile", "inference", "down"]);
  } else if (action === "up") {
    run("docker", ["info", "--format", "{{.ServerVersion}}"]);
    if (!existsSync(".env")) copyFileSync(".env.example", ".env");
    const config = readFileSync(".env", "utf8");
    let secret =
      process.env.VIGILON_INFERENCE_TOKEN ||
      config.match(/^VIGILON_INFERENCE_TOKEN=(.+)$/m)?.[1]?.trim();
    if (!secret) {
      secret = randomBytes(32).toString("hex");
      const updated = /^VIGILON_INFERENCE_TOKEN=.*$/m.test(config)
        ? config.replace(
            /^VIGILON_INFERENCE_TOKEN=.*$/m,
            `VIGILON_INFERENCE_TOKEN=${secret}`,
          )
        : config.trimEnd() + `\nVIGILON_INFERENCE_TOKEN=${secret}\n`;
      writeFileSync(".env", updated);
      if (process.platform !== "win32") chmodSync(".env", 0o600);
    }
    const python = process.platform === "win32" ? "py" : "python3";
    const flags = process.platform === "win32" ? ["-3.11"] : [];
    const environment = {
      ...process.env,
      PYTHONPATH: resolve("services/inference"),
      VIGILON_INFERENCE_TOKEN: secret,
    };
    run(python, [...flags, "-m", "vigilon_inference.registry"], environment);
    run(
      "docker",
      ["compose", "--profile", "inference", "up", "--build", "--wait"],
      environment,
    );
    console.log(
      "VIGILON is available on the configured WEB_PORT (default 3000).",
    );
  } else {
    throw new Error("Use stack.mjs up or down");
  }
} catch (error) {
  console.error(error instanceof Error ? error.message : error);
  process.exitCode = 1;
}
