import { afterAll, beforeAll, describe, expect, setDefaultTimeout, test } from "bun:test";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { type Env, McpServerProcess } from "../support/McpServerProcess.ts";

const START_TIMEOUT_MS = 120_000;
setDefaultTimeout(START_TIMEOUT_MS);

const PLUGIN_ROOT = join(import.meta.dir, "../../../plugins/github-readonly");
const SERVER_ARGS: string[] = JSON.parse(readFileSync(join(PLUGIN_ROOT, ".mcp.json"), "utf8")).mcpServers.github.args;
const START_SCRIPT = process.platform === "win32" ? "start.cmd" : "start";
const UNREACHABLE_URL = "http://127.0.0.1:9/archive";

type Tool = { name: string; annotations?: { readOnlyHint?: boolean } };

let workDir: string;
let installedDataDir: string;

beforeAll(async () => {
  workDir = mkdtempSync(join(tmpdir(), "プラグイン "));
  installedDataDir = newDataDir();
  await listTools(installedDataDir);
}, START_TIMEOUT_MS);

afterAll(() => {
  rmSync(workDir, { recursive: true, force: true });
});

const newDir = () => mkdtempSync(join(workDir, "test "));
const newDataDir = () => join(newDir(), "plugin data");

/** assets.txt の、正規表現に一致する部分を書き換えたプラグインを作る。 */
function copyPlugin(pattern: RegExp, replacement: string): string {
  const pluginRoot = join(newDir(), "github plugin");
  cpSync(PLUGIN_ROOT, pluginRoot, { recursive: true });
  const assetsPath = join(pluginRoot, "bootstrap/assets.txt");
  writeFileSync(assetsPath, readFileSync(assetsPath, "utf8").replace(pattern, replacement));
  return pluginRoot;
}

const startCommand = (pluginRoot: string) => [join(pluginRoot, "bootstrap", START_SCRIPT), ...SERVER_ARGS];

const pluginEnv = (dataDir: string): Env => ({
  ...process.env,
  GITHUB_PERSONAL_ACCESS_TOKEN: undefined,
  GITHUB_TOKEN: undefined,
  GH_TOKEN: undefined,
  CLAUDE_PLUGIN_DATA: dataDir,
});

async function listTools(dataDir: string, pluginRoot = PLUGIN_ROOT): Promise<Tool[]> {
  await using server = await McpServerProcess.start(startCommand(pluginRoot), pluginEnv(dataDir));
  const tools: Tool[] = [];
  let cursor: string | undefined;
  do {
    const { result } = await server.request("tools/list", { cursor });
    tools.push(...result.tools);
    cursor = result.nextCursor;
  } while (cursor);
  return tools;
}

/** 起動に失敗することを確かめ、標準エラー出力を返す。 */
function startAndFail(pluginRoot: string, dataDir: string): string {
  const { exitCode, stdout, stderr } = Bun.spawnSync(startCommand(pluginRoot), {
    env: pluginEnv(dataDir),
    stdin: "ignore",
  });
  expect(exitCode).not.toBe(0);
  expect(stdout.toString()).toBe("");
  return stderr.toString();
}

describe("起動", () => {
  test("使えるツールは、すべて読み取り専用である", async () => {
    const tools = await listTools(installedDataDir);

    expect(tools).not.toBeEmpty();
    expect(tools.filter(({ annotations }) => !annotations?.readOnlyHint)).toEqual([]);
  });

  test("2回目からは、取得せずに起動する", async () => {
    const pluginRoot = copyPlugin(/https:\/\/\S+/g, UNREACHABLE_URL);

    expect(await listTools(installedDataDir, pluginRoot)).not.toBeEmpty();
  });

  test("同時に起動しても、どちらも使えて途中のファイルを残さない", async () => {
    const dataDir = newDataDir();

    const [first, second] = await Promise.all([listTools(dataDir), listTools(dataDir)]);

    expect(first).not.toBeEmpty();
    expect(first).toEqual(second);
    expect(readdirSync(dataDir)).toHaveLength(1);
  });
});

describe("起動の失敗", () => {
  test("ハッシュが最後の1文字だけ違っても、起動せずファイルを残さない", () => {
    const pluginRoot = copyPlugin(/\b([0-9a-f]{63})[0-9a-f]\b/g, "$1x");
    const dataDir = newDataDir();

    expect(startAndFail(pluginRoot, dataDir)).toMatch(/ハッシュが一致しません|Hash mismatch/);
    expect(readdirSync(dataDir)).toEqual([]);
  });

  test("取得できなければ、起動せずファイルを残さない", () => {
    const pluginRoot = copyPlugin(/https:\/\/\S+/g, UNREACHABLE_URL);
    const dataDir = newDataDir();

    startAndFail(pluginRoot, dataDir);

    expect(readdirSync(dataDir)).toEqual([]);
  });

  test("名前の前半だけが同じ環境しかなければ、対応していないと伝える", () => {
    const pluginRoot = copyPlugin(/^(\S+) /gm, "$1-other ");
    const dataDir = newDataDir();

    expect(startAndFail(pluginRoot, dataDir)).toMatch(/対応していない環境です|Unsupported platform/);
    expect(existsSync(dataDir)).toBe(false);
  });
});
