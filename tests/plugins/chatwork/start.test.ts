import { afterAll, beforeAll, describe, expect, setDefaultTimeout, test } from "bun:test";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { type Env, McpServerProcess } from "../support/McpServerProcess.ts";

const START_TIMEOUT_MS = 120_000;
setDefaultTimeout(START_TIMEOUT_MS);

const PLUGIN_ROOT = join(import.meta.dir, "../../../plugins/chatwork");
const readJson = (path: string) => JSON.parse(readFileSync(join(PLUGIN_ROOT, path), "utf8"));
const MCP_SERVER = readJson(".mcp.json").mcpServers.chatwork;
const { always_on: ALWAYS_ON, ...SWITCHES }: Record<string, string[]> = readJson("tools.json");
const SWITCH_NAMES = Object.keys(SWITCHES);
const UNREACHABLE_URL = "http://127.0.0.1:9";

let workDir: string;
let installedPlugin: string;

beforeAll(async () => {
  workDir = mkdtempSync(join(tmpdir(), "プラグイン "));
  installedPlugin = copyPlugin();
  await listTools(installedPlugin);
}, START_TIMEOUT_MS);

afterAll(() => {
  rmSync(workDir, { recursive: true, force: true });
});

const newDir = () => mkdtempSync(join(workDir, "test "));

/** まだ何も取得していないプラグインを作る。 */
function copyPlugin(): string {
  const pluginRoot = join(newDir(), "chatwork plugin");
  cpSync(PLUGIN_ROOT, pluginRoot, { recursive: true, filter: (source) => basename(source) !== "node_modules" });
  return pluginRoot;
}

function startCommand(pluginRoot: string): string[] {
  const args = MCP_SERVER.args.map((arg: string) => arg.replace("${CLAUDE_PLUGIN_ROOT}", pluginRoot));
  return [Bun.which(MCP_SERVER.command)!, ...args];
}

function pluginEnv(settings: Env = {}): Env {
  const inherited = Object.entries(process.env).filter(
    ([name]) => !name.startsWith("CHATWORK_") && name !== "CLAUDE_CODE_REMOTE",
  );
  return { ...Object.fromEntries(inherited), ...settings };
}

async function request(command: string[], env: Env, method: string, params: object = {}) {
  await using server = await McpServerProcess.start(command, env);
  return await server.request(method, params);
}

const toolNames = (response: any): string[] => response.result.tools.map(({ name }: { name: string }) => name).sort();

const listTools = async (pluginRoot: string, settings?: Env) =>
  toolNames(await request(startCommand(pluginRoot), pluginEnv(settings), "tools/list"));

const callTool = (name: string, settings?: Env) =>
  request(startCommand(installedPlugin), pluginEnv(settings), "tools/call", { name, arguments: {} });

const toolsWith = (...switches: string[]) => [ALWAYS_ON!, ...switches.map((name) => SWITCHES[name]!)].flat().sort();

describe("取得", () => {
  test("初回の同時起動で取得が競合しても、次の起動では使える", async () => {
    const pluginRoot = copyPlugin();
    const settings = { BUN_INSTALL_CACHE_DIR: newDir() };
    const start = () =>
      Bun.spawn(startCommand(pluginRoot), { env: pluginEnv(settings), stdin: "ignore", stdout: "ignore" }).exited;

    await Promise.all([start(), start()]);

    expect(await listTools(pluginRoot, settings)).toEqual(toolsWith());
  });

  test("2回目からは、取得せずに起動する", async () => {
    const offline = { BUN_CONFIG_REGISTRY: UNREACHABLE_URL, BUN_INSTALL_CACHE_DIR: newDir() };

    expect(await listTools(installedPlugin, offline)).toEqual(toolsWith());
  });

  test("MCP サーバーのハッシュが1文字だけ違っても、起動しない", () => {
    const pluginRoot = copyPlugin();
    const lockfile = join(pluginRoot, "bun.lock");
    const original = readFileSync(lockfile, "utf8");
    const tampered = original.replace('"sha512-CxTY', '"sha512-CxTZ');
    expect(tampered).not.toBe(original);
    writeFileSync(lockfile, tampered);

    const { exitCode, stderr } = Bun.spawnSync(startCommand(pluginRoot), {
      env: pluginEnv({ BUN_INSTALL_CACHE_DIR: newDir() }),
      stdin: "ignore",
    });

    expect(exitCode).not.toBe(0);
    expect(stderr.toString()).toContain("Integrity check failed");
  });
});

describe("ツールのスイッチ", () => {
  test("上流のすべてのツールが、常に使えるかスイッチのどれか1つに分類されている", async () => {
    const server = join(installedPlugin, "node_modules/@chatwork/mcp-server/dist/index.js");

    const response = await request([process.execPath, server], pluginEnv(), "tools/list");

    expect(toolNames(response)).toEqual(toolsWith(...SWITCH_NAMES));
  });

  test.each(SWITCH_NAMES)("%s は、環境変数があればそれを使い、なければプラグインの設定を使う", (name) => {
    const variable = `CHATWORK_${name.toUpperCase()}`;

    expect(MCP_SERVER.env[variable]).toBe(`\${${variable}:-\${user_config.${name}}}`);
  });

  test.each(SWITCH_NAMES)("%s だけをオンにすると、そのツールだけが加わる", async (name) => {
    const settings = Object.fromEntries(
      SWITCH_NAMES.map((other) => [`CHATWORK_${other.toUpperCase()}`, String(other === name)]),
    );

    expect(await listTools(installedPlugin, settings)).toEqual(toolsWith(name));
  });

  test("オフのツールは、呼び出しも拒否する", async () => {
    const { error } = await callTool("delete_room_message");

    expect(error.message).toContain("オフになっています");
  });
});

describe("トークン", () => {
  const MISSING_TOKEN_MESSAGE = "CHATWORK_API_TOKEN is not set";

  test("PC で設定していなければ、その旨を返す", async () => {
    const { result } = await callTool("get_me");

    expect(result.content[0].text).toContain(MISSING_TOKEN_MESSAGE);
  });

  test("クラウドでは、設定していなくても Chatwork に接続する", async () => {
    const { result } = await callTool("get_me", { CLAUDE_CODE_REMOTE: "true" });

    expect(result.content[0].text).not.toContain(MISSING_TOKEN_MESSAGE);
  });
});
