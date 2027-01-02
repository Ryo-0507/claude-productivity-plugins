import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import type { Guild } from "../models/Guild.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z.object({});

export class ListChannelsTool implements ITool<typeof inputSchema> {
  readonly name = "list_channels";
  readonly description = "Bot が参加している Discord のサーバーとチャンネルの、名前と ID の一覧を返す。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute(): Promise<string> {
    const guilds = await this.discord.getGuilds();
    if (guilds.length === 0) {
      return "Bot が参加しているサーバーはありません";
    }
    return (await Promise.all(guilds.map((guild) => this.describe(guild)))).join("\n\n");
  }

  private async describe(guild: Guild): Promise<string> {
    const channels = await this.discord.getChannels(guild.id);
    return [
      `サーバー：${guild.name}（ID: ${guild.id}）`,
      ...channels.map(({ id, name }) => `- ${name}（ID: ${id}）`),
    ].join("\n");
  }
}
