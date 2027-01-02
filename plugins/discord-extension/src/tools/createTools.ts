import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { CreateThreadTool } from "./CreateThreadTool.ts";
import { DeleteMessageTool } from "./DeleteMessageTool.ts";
import { EditMessageTool } from "./EditMessageTool.ts";
import type { ITool } from "./ITool.ts";
import { ListChannelsTool } from "./ListChannelsTool.ts";
import { PostMessageTool } from "./PostMessageTool.ts";
import { ReadMessagesTool } from "./ReadMessagesTool.ts";
import { SearchMembersTool } from "./SearchMembersTool.ts";
import { SearchMessagesTool } from "./SearchMessagesTool.ts";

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
