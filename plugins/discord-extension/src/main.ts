import { DiscordClient } from "./client/discordclient/DiscordClient.ts";
import { DiscordHttpClient } from "./client/httpclient/DiscordHttpClient.ts";
import { DiscordMcpServer } from "./mcp/DiscordMcpServer.ts";
import { createTools } from "./tools/createTools.ts";

const CLOUD_PLACEHOLDER_TOKEN = "replaced-by-network-secret";

const isCloud = process.env.CLAUDE_CODE_REMOTE === "true";
const token = process.env.DISCORD_BOT_TOKEN || (isCloud ? CLOUD_PLACEHOLDER_TOKEN : "");

const discord = new DiscordClient(new DiscordHttpClient(token));

new DiscordMcpServer(createTools(discord, process.env)).start();
