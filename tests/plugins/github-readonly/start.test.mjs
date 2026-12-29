import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { after, suite, test } from "node:test";

const PLUGIN_ROOT = join(import.meta.dirname, "../../../plugins/github-readonly");
const IS_WINDOWS = process.platform === "win32";
const { args: SERVER_ARGS } = JSON.parse(readFileSync(join(PLUGIN_ROOT, ".mcp.json"), "utf8")).mcpServers.github;
const ENV_WITHOUT_TOKENS = Object.fromEntries(Object.entries(process.env)
  .filter(([name]) => !/^(GITHUB_PERSONAL_ACCESS_TOKEN|GITHUB_TOKEN|GH_TOKEN)$/i.test(name)));

const tempDir = mkdtempSync(join(tmpdir(), "github readonly plugin "));
after(() => rmSync(tempDir, { recursive: true, force: true, maxRetries: 5 }));

function startPlugin({ pluginRoot = PLUGIN_ROOT, dataDirectory }) {
  const start = join(pluginRoot, "bootstrap", IS_WINDOWS ? "start.cmd" : "start");
  // 日本語版 Windows の文字コードでも、start.cmd の日本語のコメントで誤動作しないことを確かめる
  const command = IS_WINDOWS ? `chcp 932 > nul < nul && "${start}" ${SERVER_ARGS.map((arg) => `"${arg}"`).join(" ")}` : start;
  const child = spawn(command, IS_WINDOWS ? [] : SERVER_ARGS, {
    shell: IS_WINDOWS,
    stdio: ["pipe", "pipe", "pipe"],
    env: { ...ENV_WITHOUT_TOKENS, CLAUDE_PLUGIN_ROOT: pluginRoot, CLAUDE_PLUGIN_DATA: dataDirectory },
  });
  const pending = new Map();
  let stderr = "";
  child.stderr.on("data", (data) => { stderr += data; });
  child.stdin.on("error", () => {});
  createInterface({ input: child.stdout }).on("line", (line) => {
    const message = JSON.parse(line);
    pending.get(message.id)?.resolve(message.result);
  });
  const exited = new Promise((resolve) => child.on("close", (code) => {
    pending.forEach(({ reject }) => reject(new Error(`終了コード ${code}: ${stderr}`)));
    resolve({ code, stderr });
  }));
  const send = (message) => child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`);
  const request = (method, params) => new Promise((resolve, reject) => {
    const id = pending.size + 1;
    pending.set(id, { resolve, reject });
    send({ id, method, params });
  });
  const close = () => {
    child.stdin.end();
    return exited;
  };
  return { exited, send, request, close };
}

async function listTools(options) {
  const { send, request, close } = startPlugin(options);
  await request("initialize", {
    protocolVersion: "2025-06-18",
    capabilities: {},
    clientInfo: { name: "test", version: "0" },
  });
  send({ method: "notifications/initialized" });
  const tools = [];
  let cursor;
  do {
    const page = await request("tools/list", cursor ? { cursor } : {});
    tools.push(...page.tools);
    cursor = page.nextCursor;
  } while (cursor);
  await close();
  return tools;
}

suite("github-readonly の起動", () => {
  test("使えるツールは、すべて読み取り専用である", async () => {
    const tools = await listTools({ dataDirectory: join(tempDir, "data") });

    assert.notEqual(tools.length, 0);
    assert.deepEqual(tools.filter(({ annotations }) => annotations?.readOnlyHint !== true).map(({ name }) => name), []);
  });

  test("同時に起動しても、どちらも使えて、途中のファイルを残さない", async () => {
    const dataDirectory = join(tempDir, "concurrent data");

    const [first, second] = await Promise.all([1, 2].map(() => listTools({ dataDirectory })));

    assert.notEqual(first.length, 0);
    assert.deepEqual(first, second);
    assert.equal(readdirSync(dataDirectory).length, 1);
  });

  test("ハッシュが違えば、起動せずに止まり、ファイルを残さない", async () => {
    const pluginRoot = join(tempDir, "tampered plugin");
    const dataDirectory = join(tempDir, "tampered data");
    cpSync(PLUGIN_ROOT, pluginRoot, { recursive: true });
    const assetsPath = join(pluginRoot, "bootstrap", "assets.txt");
    writeFileSync(assetsPath, readFileSync(assetsPath, "utf8").replaceAll(/ [0-9a-f]{64} /g, ` ${"0".repeat(64)} `));

    const { code, stderr } = await startPlugin({ pluginRoot, dataDirectory }).exited;

    assert.notEqual(code, 0);
    assert.match(stderr, /ハッシュが一致しません|Hash mismatch/);
    assert.deepEqual(readdirSync(dataDirectory), []);
  });
});
