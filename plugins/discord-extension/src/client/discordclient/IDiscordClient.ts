import type { Channel } from "../../models/Channel.ts";
import type { Guild } from "../../models/Guild.ts";
import type { Member } from "../../models/Member.ts";
import type { MessageSearchCondition } from "../../models/MessageSearchCondition.ts";
import type { MessageSearchResult } from "../../models/MessageSearchResult.ts";

export interface IDiscordClient {
  getGuilds(): Promise<Guild[]>;
  getChannels(guildId: string): Promise<Channel[]>;
  searchMembers(guildId: string, name: string): Promise<Member[]>;
  searchMessages(guildId: string, condition: MessageSearchCondition): Promise<MessageSearchResult>;
}
