import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { after, before, suite, test } from "node:test";

const PLUGIN_ROOT = join(import.meta.dirname, "../../../plugins/chatwork");
const IS_WINDOWS = process.platform === "win32";
const { always_on: ALWAYS_ON, ...TOOLS_BY_SWITCH } = JSON.parse(readFileSync(join(PLUGIN_ROOT, "tools.json"), "utf8"));
const ALL_TOOLS = [...ALWAYS_ON, ...Object.values(TOOLS_BY_SWITCH).flat()];
const TWO_DAYS_AGO = new Date(Date.now() - 2 * 24 * 60 * 60 * 1000);

// 利用者の PC に Node.js が入っていない状態にする
const PATH_WITHOUT_NODE = {
  win32: `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}\\System32\\WindowsPowerShell\\v1.0`,
  darwin: "/usr/bin:/bin",
}[process.platform] ?? process.env.PATH;
const BASE_ENV = Object.fromEntries(Object.entries(process.env)
  .filter(([name]) => !/^(PATH|CHATWORK_.*|CLAUDE_CODE_REMOTE)$/i.test(name)));

const tempDir = mkdtempSync(join(tmpdir(), "chatwork plugin "));
const dataDir = join(tempDir, "data");
after(() => rmSync(tempDir, { recursive: true, force: true, maxRetries: 5 }));

function startPlugin({ env = {}, pluginRoot = PLUGIN_ROOT, dataDirectory = dataDir } = {}) {
  const start = join(pluginRoot, "bootstrap", IS_WINDOWS ? "start.cmd" : "start");
  const launcher = join(pluginRoot, "launcher.mjs");
  return spawnServer(IS_WINDOWS ? `"${start}" "${launcher}"` : start, IS_WINDOWS ? [] : [launcher], {
    shell: IS_WINDOWS,
    env: {
      ...BASE_ENV,
      PATH: PATH_WITHOUT_NODE,
      NODE_USE_ENV_PROXY: "1",
      CLAUDE_PLUGIN_ROOT: pluginRoot,
      CLAUDE_PLUGIN_DATA: dataDirectory,
      ...env,
    },
  });
}

function spawnServer(command, args, options) {
  const child = spawn(command, args, { ...options, stdio: ["pipe", "pipe", "pipe"] });
  const pending = new Map();
  let stderr = "";
  child.stderr.on("data", (data) => { stderr += data; });
  child.stdin.on("error", () => {});
  createInterface({ input: child.stdout }).on("line", (line) => {
    const message = JSON.parse(line);
    pending.get(message.id)?.resolve(message);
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
  return {
    exited,
    request,
    async initialize() {
      await request("initialize", {
        protocolVersion: "2025-06-18",
        capabilities: {},
        clientInfo: { name: "test", version: "0" },
      });
      send({ method: "notifications/initialized" });
    },
    async close() {
      child.stdin.end();
      await exited;
    },
  };
}

async function withServer(server, action) {
  await server.initialize();
  try {
    return await action(server);
  } finally {
    await server.close();
  }
}

const toolNames = async ({ request }) => (await request("tools/list", {})).result.tools.map(({ name }) => name).sort();
const listTools = (options) => withServer(startPlugin(options), toolNames);
const callTool = (name, options) =>
  withServer(startPlugin(options), ({ request }) => request("tools/call", { name, arguments: {} }));
const toolsWith = (...switches) => [...ALWAYS_ON, ...switches.flatMap((name) => TOOLS_BY_SWITCH[name])].sort();

function copyPluginWithAssets(edit) {
  const pluginRoot = join(mkdtempSync(join(tempDir, "copy ")), "chatwork");
  cpSync(PLUGIN_ROOT, pluginRoot, { recursive: true });
  const assetsPath = join(pluginRoot, "bootstrap", "assets.txt");
  writeFileSync(assetsPath, edit(readFileSync(assetsPath, "utf8")));
  return pluginRoot;
}

suite("初回の起動", () => {
  test("同時に起動しても、どちらも使えて、途中のファイルを残さない", async () => {
    const dataDirectory = join(tempDir, "concurrent data");

    const results = await Promise.all([1, 2].map(() => listTools({ dataDirectory })));

    assert.deepEqual(results, [toolsWith("allow_post", "allow_task", "allow_read_status"),
      toolsWith("allow_post", "allow_task", "allow_read_status")]);
    assert.deepEqual(readdirSync(dataDirectory).filter((name) => name.startsWith("download-")), []);
  });

  test("chatwork-mcp-server のハッシュが違えば、起動せずに止まる", async () => {
    const pluginRoot = copyPluginWithAssets((assets) =>
      assets.replace(/^(chatwork-mcp-server \S+) \S+/m, `$1 ${"0".repeat(64)}`));
    const dataDirectory = join(tempDir, "tampered server data");

    const { code, stderr } = await startPlugin({ pluginRoot, dataDirectory }).exited;

    assert.notEqual(code, 0);
    assert.match(stderr, /ハッシュが一致しません/);
  });

  test("Node.js のハッシュが違えば、起動せずに止まる", { skip: process.platform === "linux" }, async () => {
    const pluginRoot = copyPluginWithAssets((assets) =>
      assets.replace(/^((?:Darwin|Windows)-\S+ \S+) \S+/gm, `$1 ${"0".repeat(64)}`));
    const dataDirectory = join(tempDir, "tampered node data");

    const { code, stderr } = await startPlugin({ pluginRoot, dataDirectory }).exited;

    assert.notEqual(code, 0);
    assert.match(stderr, /ハッシュが一致しません|Hash mismatch/);
    assert.deepEqual(readdirSync(dataDirectory), []);
  });
});

suite("2 回目以降の起動", () => {
  before(() => listTools());

  test("1 日以上前の古いファイルだけを消す", async () => {
    const oldInstall = join(dataDir, "old");
    const downloading = join(dataDir, "download-other");
    const current = readdirSync(dataDir);
    [oldInstall, downloading].forEach((path) => mkdirSync(path));
    [oldInstall, ...current.map((name) => join(dataDir, name))]
      .forEach((path) => utimesSync(path, TWO_DAYS_AGO, TWO_DAYS_AGO));

    await listTools();

    assert.deepEqual(readdirSync(dataDir).sort(), [...current, "download-other"].sort());
  });

  test("chatwork-mcp-server のすべてのツールが、「常に使える」かスイッチのどれか 1 つに分類されている", async () => {
    const [entryPoint] = readdirSync(dataDir)
      .map((name) => join(dataDir, name, "package/dist/index.js")).filter(existsSync);

    const names = await withServer(spawnServer(process.execPath, [entryPoint], { env: process.env }), toolNames);

    assert.deepEqual(names, [...ALL_TOOLS].sort());
  });

  test("設定がなければ初期値を使う", async () => {
    assert.deepEqual(await listTools(), toolsWith("allow_post", "allow_task", "allow_read_status"));
  });

  for (const name of Object.keys(TOOLS_BY_SWITCH)) {
    const allOff = Object.fromEntries(
      Object.keys(TOOLS_BY_SWITCH).map((key) => [`PLUGIN_SETTING_${key.toUpperCase()}`, "false"]));

    test(`${name} は、プラグインの設定でも環境変数でもオンにできる`, async () => {
      const key = name.toUpperCase();

      const [bySetting, byEnv] = await Promise.all([
        listTools({ env: { ...allOff, [`PLUGIN_SETTING_${key}`]: "true" } }),
        listTools({ env: { ...allOff, [`CHATWORK_${key}`]: "true" } }),
      ]);

      assert.deepEqual([bySetting, byEnv], [toolsWith(name), toolsWith(name)]);
    });
  }

  test("プラグインの設定でオンでも、環境変数でオフにできる", async () => {
    const env = { PLUGIN_SETTING_ALLOW_POST: "true", CHATWORK_ALLOW_POST: "false" };

    assert.deepEqual(await listTools({ env }), toolsWith("allow_task", "allow_read_status"));
  });

  test("オフのツールは呼び出しも拒否する", async () => {
    const { error } = await callTool("delete_room_message");

    assert.match(error.message, /^delete_room_message は、.*オフになっています$/);
  });

  test("オンのツールは chatwork-mcp-server に渡し、トークンがなければその旨を返す", async () => {
    const { result } = await callTool("get_me");

    assert.match(result.content[0].text, /CHATWORK_API_TOKEN is not set/);
  });

  test("クラウドセッションでは、トークンの設定がなくても Chatwork に接続する", async () => {
    const { result } = await callTool("get_me", { env: { CLAUDE_CODE_REMOTE: "true" } });

    assert.doesNotMatch(result.content[0].text, /CHATWORK_API_TOKEN is not set/);
  });
});
