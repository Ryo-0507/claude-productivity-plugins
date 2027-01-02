import { afterAll, beforeAll, expect, test } from "bun:test";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { cpSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { createInterface } from "node:readline";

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

/** プラグインを起動し、1 つだけリクエストを送って、結果を返す。 */
async function request(method: string, params: object = {}, settings: Record<string, string> = {}) {
  const args = MCP_SERVER.args.map((arg: string) => arg.replace("${CLAUDE_PLUGIN_ROOT}", pluginRoot));
  const server = spawn(process.execPath, args, {
    env: { ...process.env, DISCORD_BOT_TOKEN: "", CLAUDE_CODE_REMOTE: "", ...settings },
    stdio: ["pipe", "pipe", "inherit"],
  });
  const clientInfo = { name: "test", version: "0" };
  const messages = [
    { id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo } },
    { method: "notifications/initialized" },
    { id: 2, method, params },
  ];
  for (const message of messages) {
    server.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`);
  }

  for await (const line of createInterface({ input: server.stdout })) {
    const response = JSON.parse(line);
    if (response.id === 2) {
      server.stdin.end();
      await once(server, "exit");
      return response.result;
    }
  }
  throw new Error(`${method} に応答せずに終了しました`);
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
