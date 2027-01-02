import { DiscordClient } from "./client/discordclient/DiscordClient.ts";
import { DiscordHttpClient } from "./client/httpclient/DiscordHttpClient.ts";
import { DiscordMcpServer } from "./mcp/DiscordMcpServer.ts";
import { ListChannelsTool } from "./tools/ListChannelsTool.ts";
import { SearchMembersTool } from "./tools/SearchMembersTool.ts";
import { SearchMessagesTool } from "./tools/SearchMessagesTool.ts";

const CLOUD_PLACEHOLDER_TOKEN = "replaced-by-network-secret";

const isCloud = process.env.CLAUDE_CODE_REMOTE === "true";
const token = process.env.DISCORD_BOT_TOKEN || (isCloud ? CLOUD_PLACEHOLDER_TOKEN : "");

const discord = new DiscordClient(new DiscordHttpClient(token));

new DiscordMcpServer([
  new SearchMessagesTool(discord),
  new ListChannelsTool(discord),
  new SearchMembersTool(discord),
]).start();
