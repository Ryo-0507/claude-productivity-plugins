import type { Channel } from "../../models/Channel.ts";
import type { Guild } from "../../models/Guild.ts";
import type { Member } from "../../models/Member.ts";
import type { Message } from "../../models/Message.ts";
import type { MessageRange } from "../../models/MessageRange.ts";
import { type MessageSearchCondition, PAGE_SIZE, type SortOrder } from "../../models/MessageSearchCondition.ts";
import type { MessageSearchResult } from "../../models/MessageSearchResult.ts";
import type { Thread } from "../../models/Thread.ts";
import type { IHttpClient } from "../httpclient/IHttpClient.ts";
import type { IDiscordClient } from "./IDiscordClient.ts";

type ApiUser = { id: string; username: string; global_name: string | null };
type ApiMember = { nick: string | null; user: ApiUser };
type ApiChannel = { id: string; name: string; type: number; guild_id: string };
type ApiMessage = { id: string; channel_id: string; content: string; timestamp: string; author: ApiUser };
type ApiSearchResult = { total_results: number; messages: ApiMessage[][] };

const CATEGORY_TYPE = 4;
const FORUM_TYPES = [15, 16];
const MAX_MEMBERS = "100";
const DISCORD_EPOCH_MS = 1420070400000;

const ALLOWED_MENTIONS = { parse: ["users"], replied_user: true };

const SORT_PARAMS: Record<SortOrder, Record<string, string>> = {
  newest: { sort_by: "timestamp", sort_order: "desc" },
  oldest: { sort_by: "timestamp", sort_order: "asc" },
  relevance: { sort_by: "relevance" },
};

export class DiscordClient implements IDiscordClient {
  constructor(private readonly http: IHttpClient) {}

  async getGuilds(): Promise<Guild[]> {
    const guilds = await this.http.get<Guild[]>("/users/@me/guilds");
    return guilds.map(({ id, name }) => ({ id, name }));
  }

  async getChannels(guildId: string): Promise<Channel[]> {
    const channels = await this.http.get<ApiChannel[]>(`/guilds/${guildId}/channels`);
    return channels.filter(({ type }) => type !== CATEGORY_TYPE).map(({ id, name }) => ({ id, name }));
  }

  async searchMembers(guildId: string, name: string): Promise<Member[]> {
    const params = new URLSearchParams({ query: name, limit: MAX_MEMBERS });
    const members = await this.http.get<ApiMember[]>(`/guilds/${guildId}/members/search`, params);
    return members.map(({ nick, user }) => ({ id: user.id, name: nick ?? this.displayName(user) }));
  }

  async searchMessages(guildId: string, condition: MessageSearchCondition): Promise<MessageSearchResult> {
    const params = this.toSearchParams(condition);
    const result = await this.http.get<ApiSearchResult>(`/guilds/${guildId}/messages/search`, params);
    return {
      total: result.total_results,
      messages: result.messages.flat().map((message) => this.toMessage(guildId, message)),
    };
  }

  async getMessages(channelId: string, { limit, before, around }: MessageRange): Promise<Message[]> {
    const params = new URLSearchParams({ limit: String(limit) });
    if (before) params.set("before", before);
    if (around) params.set("around", around);
    const { guild_id } = await this.getChannel(channelId);
    const messages = await this.http.get<ApiMessage[]>(`/channels/${channelId}/messages`, params);
    return messages.map((message) => this.toMessage(guild_id, message)).reverse();
  }

  async postMessage(channelId: string, content: string, replyToId?: string): Promise<Message> {
    const { guild_id } = await this.getChannel(channelId);
    const message = await this.http.post<ApiMessage>(`/channels/${channelId}/messages`, {
      content,
      allowed_mentions: ALLOWED_MENTIONS,
      message_reference: replyToId ? { message_id: replyToId } : undefined,
    });
    return this.toMessage(guild_id, message);
  }

  async editMessage(channelId: string, messageId: string, content: string): Promise<Message> {
    const { guild_id } = await this.getChannel(channelId);
    const message = await this.http.patch<ApiMessage>(`/channels/${channelId}/messages/${messageId}`, {
      content,
      allowed_mentions: ALLOWED_MENTIONS,
    });
    return this.toMessage(guild_id, message);
  }

  async deleteMessage(channelId: string, messageId: string): Promise<void> {
    await this.http.delete(`/channels/${channelId}/messages/${messageId}`);
  }

  async createThreadFromMessage(channelId: string, messageId: string, name: string): Promise<Thread> {
    const thread = await this.http.post<ApiChannel>(`/channels/${channelId}/messages/${messageId}/threads`, { name });
    return this.toThread(thread);
  }

  async createForumPost(channelId: string, name: string, content: string): Promise<Thread> {
    const { type } = await this.getChannel(channelId);
    if (!FORUM_TYPES.includes(type)) {
      throw new Error("フォーラムではないチャンネルです。スレッドの元にするメッセージを指定してください");
    }
    const thread = await this.http.post<ApiChannel>(`/channels/${channelId}/threads`, {
      name,
      message: { content, allowed_mentions: ALLOWED_MENTIONS },
    });
    return this.toThread(thread);
  }

  private getChannel(channelId: string): Promise<ApiChannel> {
    return this.http.get<ApiChannel>(`/channels/${channelId}`);
  }

  private toSearchParams(condition: MessageSearchCondition): URLSearchParams {
    const params = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String((condition.page - 1) * PAGE_SIZE),
      ...SORT_PARAMS[condition.sort],
    });
    if (condition.keyword) params.set("content", condition.keyword);
    if (condition.from) params.set("min_id", this.lastIdBefore(condition.from));
    if (condition.to) params.set("max_id", this.firstIdAt(condition.to));
    condition.channelIds?.forEach((id) => params.append("channel_id", id));
    condition.authorIds?.forEach((id) => params.append("author_id", id));
    condition.has?.forEach((kind) => params.append("has", kind));
    return params;
  }

  // Discord の ID は、上位のビットが 2015 年からの経過ミリ秒になっている。
  // https://docs.discord.com/developers/reference#snowflakes
  private firstIdAt(date: Date): string {
    const elapsed = Math.max(date.getTime() - DISCORD_EPOCH_MS, 0);
    return String(BigInt(elapsed) << 22n);
  }

  private lastIdBefore(date: Date): string {
    const firstId = BigInt(this.firstIdAt(date));
    return String(firstId > 0n ? firstId - 1n : 0n);
  }

  private toMessage(guildId: string, message: ApiMessage): Message {
    return {
      id: message.id,
      content: message.content,
      authorName: this.displayName(message.author),
      postedAt: new Date(message.timestamp),
      url: `https://discord.com/channels/${guildId}/${message.channel_id}/${message.id}`,
    };
  }

  private toThread({ id, name, guild_id }: ApiChannel): Thread {
    return { id, name, url: `https://discord.com/channels/${guild_id}/${id}` };
  }

  private displayName({ global_name, username }: ApiUser): string {
    return global_name ?? username;
  }
}
