import { McpServer, type Transport } from "@modelcontextprotocol/server";
import { serveStdio } from "@modelcontextprotocol/server/stdio";
import type { ITool } from "../tools/ITool.ts";

export class DiscordMcpServer {
  constructor(private readonly tools: ITool[]) {}

  start(transport?: Transport): void {
    serveStdio(() => this.createServer(), { transport });
  }

  private createServer(): McpServer {
    const server = new McpServer({ name: "discord-extension", version: "1.0.0" });
    for (const tool of this.tools) {
      const { name, description, inputSchema } = tool;
      server.registerTool(name, { description, inputSchema }, async (input) => ({
        content: [{ type: "text", text: await tool.execute(input) }],
      }));
    }
    return server;
  }
}
