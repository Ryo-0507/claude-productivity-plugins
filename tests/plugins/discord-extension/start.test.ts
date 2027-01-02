import { afterAll, beforeAll, expect, test } from "bun:test";
import { cpSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { type Env, McpServerProcess } from "../support/McpServerProcess.ts";

const PLUGIN_ROOT = join(import.meta.dir, "../../../plugins/discord-extension");
const MCP_SERVER = JSON.parse(readFileSync(join(PLUGIN_ROOT, ".mcp.json"), "utf8")).mcpServers["discord-extension"];
const READ_TOOLS = ["list_channels", "read_messages", "search_members", "search_messages"];
const SWITCHES: [string, string[]][] = [
  ["allow_post", ["create_thread", "edit_message", "post_message"]],
  ["allow_delete", ["delete_message"]],
];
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

async function send(method: string, params: object = {}, settings: Env = {}) {
  const args = MCP_SERVER.args.map((arg: string) => arg.replace("${CLAUDE_PLUGIN_ROOT}", pluginRoot));
  const env = { ...process.env, DISCORD_BOT_TOKEN: "", DISCORD_ALLOW_POST: "", DISCORD_ALLOW_DELETE: "", CLAUDE_CODE_REMOTE: "", ...settings };
  await using server = await McpServerProcess.start([process.execPath, ...args], env);
  return await server.request(method, params);
}

const request = async (...args: Parameters<typeof send>) => (await send(...args)).result;

async function toolNames(settings: Env): Promise<string[]> {
  const { tools } = await request("tools/list", {}, settings);
  return tools.map(({ name }: { name: string }) => name).sort();
}

const callListChannels = async (settings: Record<string, string>) =>
  (await request("tools/call", { name: "list_channels", arguments: {} }, settings)).content[0].text;

test("2回目からは、取得せずに起動する", async () => {
  const offline = { BUN_CONFIG_REGISTRY: UNREACHABLE, BUN_INSTALL_CACHE_DIR: join(workDir, "empty-cache") };

  expect(await toolNames(offline)).toEqual(READ_TOOLS);
});

test.each(SWITCHES)("%s は、環境変数があればそれを使い、なければプラグインの設定を使う", (name) => {
  const variable = `DISCORD_${name.toUpperCase()}`;

  expect(MCP_SERVER.env[variable]).toBe(`\${${variable}:-\${user_config.${name}}}`);
});

test.each(SWITCHES)("%s だけをオンにすると、そのツールだけが加わる", async (name, tools) => {
  const settings = { [`DISCORD_${name.toUpperCase()}`]: "true" };

  expect(await toolNames(settings)).toEqual([...READ_TOOLS, ...tools].sort());
});

test("オフのツールは、呼び出しも拒否する", async () => {
  const deleteMessage = { name: "delete_message", arguments: { channelId: "1", messageId: "1" } };

  const { error } = await send("tools/call", deleteMessage);

  expect(error.message).toContain("delete_message");
});

test("PC でトークンを設定していなければ、その旨を返す", async () => {
  expect(await callListChannels({})).toContain("設定されていません");
});

test("クラウドでは、トークンを設定していなくても Discord に接続しようとする", async () => {
  const settings = { CLAUDE_CODE_REMOTE: "true", HTTPS_PROXY: UNREACHABLE, https_proxy: UNREACHABLE };

  expect(await callListChannels(settings)).not.toContain("設定されていません");
});
