import { InMemoryTransport } from "../../../../plugins/discord-extension/node_modules/@modelcontextprotocol/server";
import { DiscordClient } from "../../../../plugins/discord-extension/src/client/discordclient/DiscordClient.ts";
import { DiscordHttpClient } from "../../../../plugins/discord-extension/src/client/httpclient/DiscordHttpClient.ts";
import { DiscordMcpServer } from "../../../../plugins/discord-extension/src/mcp/DiscordMcpServer.ts";
import { ListChannelsTool } from "../../../../plugins/discord-extension/src/tools/ListChannelsTool.ts";
import { SearchMembersTool } from "../../../../plugins/discord-extension/src/tools/SearchMembersTool.ts";
import { SearchMessagesTool } from "../../../../plugins/discord-extension/src/tools/SearchMessagesTool.ts";

/** DiscordMcpServer を本物の部品で組み立てて起動し、Claude Code の代わりに呼び出す。 */
export class TestMcpClient {
  private constructor(private readonly transport: InMemoryTransport) {}

  static async connect(token: string): Promise<TestMcpClient> {
    const [client, server] = InMemoryTransport.createLinkedPair();
    const discord = new DiscordClient(new DiscordHttpClient(token));
    new DiscordMcpServer([
      new SearchMessagesTool(discord),
      new ListChannelsTool(discord),
      new SearchMembersTool(discord),
    ]).start(server);
    await client.start();

    const testClient = new TestMcpClient(client);
    await testClient.request("initialize", {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "test", version: "0" },
    });
    await client.send({ jsonrpc: "2.0", method: "notifications/initialized" });
    return testClient;
  }

  async callTool(name: string, args: object): Promise<{ isError: boolean; text: string }> {
    const { isError = false, content } = await this.request("tools/call", { name, arguments: args });
    return { isError, text: content[0].text };
  }

  private async request(method: string, params: Record<string, unknown>): Promise<any> {
    const response = new Promise<any>((resolve) => {
      this.transport.onmessage = resolve;
    });
    await this.transport.send({ jsonrpc: "2.0", id: 1, method, params });
    return (await response).result;
  }
}
