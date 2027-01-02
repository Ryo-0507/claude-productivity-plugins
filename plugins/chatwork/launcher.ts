import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { enabledTools } from "./enabled-tools.ts";

const SERVER_PATH = fileURLToPath(import.meta.resolve("@chatwork/mcp-server/dist/index.js"));
const CLOUD_PLACEHOLDER_TOKEN = "replaced-by-network-secret";

const env = { ...process.env };
if (env.CLAUDE_CODE_REMOTE === "true") {
  env.CHATWORK_API_TOKEN ||= CLOUD_PLACEHOLDER_TOKEN;
}

const tools = enabledTools(process.env);
const server = spawn(process.execPath, [SERVER_PATH], {
  stdio: ["pipe", "pipe", "inherit"],
  env,
});
const reply = (message: object) => process.stdout.write(`${JSON.stringify(message)}\n`);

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
    message.result.tools = message.result.tools.filter(({ name }: { name: string }) => tools.has(name));
  }
  reply(message);
});

server.on("exit", (code) => process.exit(code ?? 1));
