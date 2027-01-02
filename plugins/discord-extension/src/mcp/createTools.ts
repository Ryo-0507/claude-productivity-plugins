import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { CreateThreadTool } from "../tools/CreateThreadTool.ts";
import { DeleteMessageTool } from "../tools/DeleteMessageTool.ts";
import { EditMessageTool } from "../tools/EditMessageTool.ts";
import type { ITool } from "../tools/ITool.ts";
import { ListChannelsTool } from "../tools/ListChannelsTool.ts";
import { PostMessageTool } from "../tools/PostMessageTool.ts";
import { ReadMessagesTool } from "../tools/ReadMessagesTool.ts";
import { SearchMembersTool } from "../tools/SearchMembersTool.ts";
import { SearchMessagesTool } from "../tools/SearchMessagesTool.ts";

export function createTools(discord: IDiscordClient, env: NodeJS.ProcessEnv): ITool[] {
  const tools: ITool[] = [
    new SearchMessagesTool(discord),
    new ReadMessagesTool(discord),
    new ListChannelsTool(discord),
    new SearchMembersTool(discord),
  ];
  if (env.DISCORD_ALLOW_POST === "true") {
    tools.push(new PostMessageTool(discord), new EditMessageTool(discord), new CreateThreadTool(discord));
  }
  if (env.DISCORD_ALLOW_DELETE === "true") {
    tools.push(new DeleteMessageTool(discord));
  }
  return tools;
}
