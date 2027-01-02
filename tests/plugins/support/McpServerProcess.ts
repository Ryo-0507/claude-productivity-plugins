import { createInterface } from "node:readline";
import { Readable } from "node:stream";

export type Env = Record<string, string | undefined>;

/** プラグインの MCP サーバーを起動し、Claude Code の代わりに標準入出力でやり取りする。 */
export class McpServerProcess implements AsyncDisposable {
  private readonly process;
  private readonly lines: AsyncIterator<string>;
  private lastId = 0;

  private constructor(command: string[], env: Env) {
    // node:child_process は Windows で .cmd を起動できないため、Bun.spawn を使う
    this.process = Bun.spawn(command, { env, stdin: "pipe", stdout: "pipe", stderr: "inherit" });
    this.lines = createInterface({ input: Readable.fromWeb(this.process.stdout) })[Symbol.asyncIterator]();
  }

  static async start(command: string[], env: Env): Promise<McpServerProcess> {
    const server = new McpServerProcess(command, env);
    await server.request("initialize", {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "test", version: "0" },
    });
    server.send({ method: "notifications/initialized" });
    return server;
  }

  async request(method: string, params: object = {}): Promise<any> {
    const id = ++this.lastId;
    this.send({ id, method, params });
    for (let line = await this.lines.next(); !line.done; line = await this.lines.next()) {
      const response = JSON.parse(line.value);
      if (response.id === id) {
        return response;
      }
    }
    throw new Error(`${method} に応答せずに終了しました`);
  }

  async [Symbol.asyncDispose](): Promise<void> {
    this.process.stdin.end();
    await this.process.exited;
  }

  private send(message: object): void {
    this.process.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`);
    this.process.stdin.flush();
  }
}
