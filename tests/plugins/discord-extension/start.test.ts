import { afterAll, beforeAll, expect, test } from "bun:test";
import { cpSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { type Env, McpServerProcess } from "../support/McpServerProcess.ts";

const PLUGIN_ROOT = join(import.meta.dir, "../../../plugins/discord-extension");
const MCP_SERVER = JSON.parse(readFileSync(join(PLUGIN_ROOT, ".mcp.json"), "utf8")).mcpServers["discord-extension"];
const INSTALL_TIMEOUT_MS = 120_000;
const UNREACHABLE = "http://127.0.0.1:9";

let workDir: string;
let pluginRoot: string;

beforeAll(async () => {
  workDir = mkdtempSync(join(tmpdir(), "取得済み "));
  pluginRoot = join(workDir, "discord extension");
  cpSync(PLUGIN_ROOT, pluginRoot, { recursive: true, filter: (source) => basename(source) !== "node_modules" });
  await request("tools/list");
}, INSTALL_TIMEOUT_MS);

afterAll(() => {
  rmSync(workDir, { recursive: true, force: true });
});

async function request(method: string, params: object = {}, settings: Env = {}) {
  const args = MCP_SERVER.args.map((arg: string) => arg.replace("${CLAUDE_PLUGIN_ROOT}", pluginRoot));
  const env = { ...process.env, DISCORD_BOT_TOKEN: "", CLAUDE_CODE_REMOTE: "", ...settings };
  await using server = await McpServerProcess.start([process.execPath, ...args], env);
  return (await server.request(method, params)).result;
}

const callListChannels = async (settings: Record<string, string>) =>
  (await request("tools/call", { name: "list_channels", arguments: {} }, settings)).content[0].text;

test("2回目からは、取得せずに起動し、決めたツールだけを提供する", async () => {
  const offline = { BUN_CONFIG_REGISTRY: UNREACHABLE, BUN_INSTALL_CACHE_DIR: join(workDir, "empty-cache") };

  const { tools } = await request("tools/list", {}, offline);

  expect(tools.map(({ name }: { name: string }) => name).sort()).toEqual([
    "list_channels",
    "search_members",
    "search_messages",
  ]);
});

test("PC でトークンを設定していなければ、その旨を返す", async () => {
  expect(await callListChannels({})).toContain("設定されていません");
});

test("クラウドでは、トークンを設定していなくても Discord に接続しようとする", async () => {
  const settings = { CLAUDE_CODE_REMOTE: "true", HTTPS_PROXY: UNREACHABLE, https_proxy: UNREACHABLE };

  expect(await callListChannels(settings)).not.toContain("設定されていません");
});
