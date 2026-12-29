import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { enabledTools } from "./enabled-tools.mjs";
import { installServer } from "./install-server.mjs";

// クラウドでは、ネットワークシークレットに登録した本物のトークンに通信の途中で置き換わる
const CLOUD_PLACEHOLDER_TOKEN = "replaced-by-network-secret";

const env = { ...process.env };
if (env.CLAUDE_CODE_REMOTE === "true") {
  env.CHATWORK_API_TOKEN ||= CLOUD_PLACEHOLDER_TOKEN;
}

const tools = enabledTools(process.env);
const server = spawn(process.execPath, [await installServer(process.env.CLAUDE_PLUGIN_DATA)], {
  stdio: ["pipe", "pipe", "inherit"],
  env,
});
const reply = (message) => process.stdout.write(`${JSON.stringify(message)}\n`);

createInterface({ input: process.stdin })
  .on("line", (line) => {
    const { id, method, params } = JSON.parse(line);
    if (method === "tools/call" && !tools.has(params.name)) {
      const message = `${params.name} は、Chatwork プラグインの設定でオフになっています`;
      reply({ jsonrpc: "2.0", id, error: { code: -32602, message } });
      return;
    }
    server.stdin.write(`${line}\n`);
  })
  .on("close", () => server.stdin.end());

createInterface({ input: server.stdout }).on("line", (line) => {
  const message = JSON.parse(line);
  if (message.result?.tools) {
    message.result.tools = message.result.tools.filter(({ name }) => tools.has(name));
  }
  reply(message);
});

server.on("exit", (code) => process.exit(code ?? 1));
