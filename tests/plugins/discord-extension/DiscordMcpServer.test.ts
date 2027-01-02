import { afterEach, beforeEach, describe, expect, mock, test } from "bun:test";
import { FakeDiscord } from "./support/FakeDiscord.ts";
import { TestMcpClient } from "./support/TestMcpClient.ts";

const API_URL = "https://discord.com/api/v10";
const GUILD_ID = "100";
const MAX_ATTEMPTS = 5;

const ids = (count: number) => Array.from({ length: count }, (_, i) => String(i + 1));
const repeat = <T>(count: number, value: T): T[] => Array(count).fill(value);

let discord: FakeDiscord;
let claude: TestMcpClient;

beforeEach(async () => {
  discord = new FakeDiscord();
  claude = await TestMcpClient.connect("secret");
});

afterEach(() => {
  mock.restore();
});

describe("search_messages", () => {
  const NOT_FOUND = { body: { total_results: 0, messages: [] } };
  const search = (input: object = {}) => claude.callTool("search_messages", { guildId: GUILD_ID, ...input });

  test("条件を指定しなければ、サーバー全体を新しい順に検索する", async () => {
    discord.respond(NOT_FOUND);

    await search();

    const [request] = discord.requests;
    expect(request!.url).toBe(`${API_URL}/guilds/${GUILD_ID}/messages/search`);
    expect(request!.params.toString()).toBe("limit=25&offset=0&sort_by=timestamp&sort_order=desc");
  });

  test.each<[string, object, Record<string, string[]>]>([
    ["キーワード：1 文字", { keyword: "a" }, { content: ["a"] }],
    ["キーワード：日本語・空白・記号", { keyword: "会議 メモ&x=1" }, { content: ["会議 メモ&x=1"] }],
    ["キーワード：上限の 1024 文字", { keyword: "あ".repeat(1024) }, { content: ["あ".repeat(1024)] }],
    ["キーワード：空なら絞り込まない", { keyword: "" }, { content: [] }],
    ["チャンネル：0 件なら絞り込まない", { channelIds: [] }, { channel_id: [] }],
    ["チャンネル：1 件", { channelIds: ids(1) }, { channel_id: ids(1) }],
    ["チャンネル：上限の 500 件", { channelIds: ids(500) }, { channel_id: ids(500) }],
    ["投稿者：1 件", { authorIds: ids(1) }, { author_id: ids(1) }],
    ["投稿者：上限の 100 件", { authorIds: ids(100) }, { author_id: ids(100) }],
    ["含まれるもの：1 種類", { has: ["file"] }, { has: ["file"] }],
    ["含まれるもの：複数", { has: ["image", "link"] }, { has: ["image", "link"] }],
    ["並び順：新しい順", { sort: "newest" }, { sort_by: ["timestamp"], sort_order: ["desc"] }],
    ["並び順：古い順", { sort: "oldest" }, { sort_by: ["timestamp"], sort_order: ["asc"] }],
    ["並び順：関連度順", { sort: "relevance" }, { sort_by: ["relevance"], sort_order: [] }],
    ["ページ：最初", { page: 1 }, { offset: ["0"] }],
    ["ページ：2 ページ目", { page: 2 }, { offset: ["25"] }],
    ["ページ：最後の 400", { page: 400 }, { offset: ["9975"] }],
    ["開始：Discord の基準の日時より前", { from: "2014-12-31T23:59:59.999Z" }, { min_id: ["0"], max_id: [] }],
    ["開始：Discord の基準の日時", { from: "2015-01-01T00:00:00.000Z" }, { min_id: ["0"] }],
    ["開始：基準の 1 ミリ秒後（その時刻を含む）", { from: "2015-01-01T00:00:00.001Z" }, { min_id: ["4194303"] }],
    ["終了：Discord の基準の日時より前", { to: "2014-12-31T23:59:59.999Z" }, { max_id: ["0"], min_id: [] }],
    ["終了：基準の 1 ミリ秒後（その時刻を含まない）", { to: "2015-01-01T00:00:00.001Z" }, { max_id: ["4194304"] }],
    ["期間：日本時間の 1 ミリ秒後", { to: "2015-01-01T09:00:00.001+09:00" }, { max_id: ["4194304"] }],
  ])("受け付ける条件 %s", async (_, input, expected) => {
    discord.respond(NOT_FOUND);

    expect((await search(input)).isError).toBe(false);

    const [request] = discord.requests;
    for (const [name, values] of Object.entries(expected)) {
      expect(request!.params.getAll(name)).toEqual(values);
    }
  });

  test.each<[string, object]>([
    ["サーバー：空", { guildId: "" }],
    ["サーバー：別の API を指すパス", { guildId: "../users" }],
    ["サーバー：数字のあとに文字", { guildId: "100a" }],
    ["キーワード：上限を 1 文字超える", { keyword: "あ".repeat(1025) }],
    ["チャンネル：ID ではなく名前", { channelIds: ["general"] }],
    ["チャンネル：上限を 1 件超える", { channelIds: ids(501) }],
    ["投稿者：上限を 1 件超える", { authorIds: ids(101) }],
    ["含まれるもの：ない種類", { has: ["pdf"] }],
    ["並び順：ない順番", { sort: "random" }],
    ["ページ：最初より 1 つ前", { page: 0 }],
    ["ページ：最後より 1 つ後", { page: 401 }],
    ["ページ：小数", { page: 1.5 }],
    ["開始：日付だけ", { from: "2026-12-01" }],
    ["開始：時差がない", { from: "2026-12-01T00:00:00" }],
    ["終了：存在しない日付", { to: "2026-02-29T00:00:00Z" }],
  ])("受け付けない条件 %s", async (_, input) => {
    expect((await search(input)).isError).toBe(true);
    expect(discord.requests).toEqual([]);
  });

  const TARO = { id: "7", username: "taro", global_name: "太郎" };
  const HOOK = { id: "8", username: "hook", global_name: null };
  const message = (id: string, content: string, author: object) => [
    { id, content, author, channel_id: "5", timestamp: "2026-12-01T00:00:00+00:00" },
  ];
  const header = (name: string, id: string) =>
    `${name} 2026-12-01T00:00:00.000Z https://discord.com/channels/${GUILD_ID}/5/${id}`;

  test.each<[string, number, object[][], string[]]>([
    ["0 件", 0, [], ["全 0 件のうち、1 ページ目の 0 件"]],
    ["1 件", 1, [message("10", "こんにちは", TARO)], [
      "全 1 件のうち、1 ページ目の 1 件",
      `${header("太郎", "10")}\nこんにちは`,
    ]],
    ["複数件で、続きがある", 30, [message("10", "1 行目\n2 行目", TARO), message("9", "通知", HOOK)], [
      "全 30 件のうち、1 ページ目の 2 件",
      `${header("太郎", "10")}\n1 行目\n2 行目`,
      `${header("hook", "9")}\n通知`,
    ]],
    ["本文が空", 1, [message("10", "", TARO)], [
      "全 1 件のうち、1 ページ目の 1 件",
      `${header("太郎", "10")}\n（本文なし）`,
    ]],
  ])("検索結果 %s", async (_, total, messages, expected) => {
    discord.respond({ body: { total_results: total, messages } });

    expect(await search()).toEqual({ isError: false, text: expected.join("\n\n") });
  });
});

describe("list_channels", () => {
  const CATEGORY = { id: "1", name: "カテゴリー", type: 4 };
  const TEXT = { id: "2", name: "雑談", type: 0 };
  const FORUM = { id: "3", name: "質問", type: 15 };

  test.each<[string, object[], object[][], string]>([
    ["サーバーが 0 件", [], [], "Bot が参加しているサーバーはありません"],
    ["チャンネルが 0 件", [{ id: "100", name: "開発" }], [[]], "サーバー：開発（ID: 100）"],
    ["カテゴリーは除く", [{ id: "100", name: "開発" }], [[CATEGORY, TEXT, FORUM]],
      "サーバー：開発（ID: 100）\n- 雑談（ID: 2）\n- 質問（ID: 3）"],
    ["サーバーが複数", [{ id: "100", name: "開発" }, { id: "200", name: "営業" }], [[TEXT], [FORUM]],
      "サーバー：開発（ID: 100）\n- 雑談（ID: 2）\n\nサーバー：営業（ID: 200）\n- 質問（ID: 3）"],
  ])("%s", async (_, guilds, channels, expected) => {
    discord.respond({ body: guilds }, ...channels.map((body) => ({ body })));

    expect(await claude.callTool("list_channels", {})).toEqual({ isError: false, text: expected });
    expect(discord.requests.map(({ url }) => url)).toEqual([
      `${API_URL}/users/@me/guilds`,
      ...guilds.map((guild) => `${API_URL}/guilds/${(guild as { id: string }).id}/channels`),
    ]);
  });
});

describe("search_members", () => {
  const searchMembers = (input: object) => claude.callTool("search_members", { guildId: GUILD_ID, ...input });
  const member = (id: string, nick: string | null, global_name: string | null) => ({
    nick,
    user: { id, username: `user${id}`, global_name },
  });

  test.each<[string, object[], string]>([
    ["0 件", [], "名前が「た」で始まるメンバーは見つかりません"],
    ["ニックネームがある", [member("1", "たろちゃん", "太郎")], "- たろちゃん（ID: 1）"],
    ["ニックネームがない", [member("1", null, "太郎")], "- 太郎（ID: 1）"],
    ["ユーザー名だけ", [member("1", null, null)], "- user1（ID: 1）"],
    ["複数件", [member("1", "A", null), member("2", "B", null)], "- A（ID: 1）\n- B（ID: 2）"],
  ])("見つかったメンバー %s", async (_, members, expected) => {
    discord.respond({ body: members });

    expect(await searchMembers({ name: "た" })).toEqual({ isError: false, text: expected });

    const [request] = discord.requests;
    expect(request!.url).toBe(`${API_URL}/guilds/${GUILD_ID}/members/search`);
    expect(Object.fromEntries(request!.params)).toEqual({ query: "た", limit: "100" });
  });

  test.each<[string, object]>([
    ["名前が空", { name: "" }],
    ["名前がない", {}],
    ["サーバーの ID が数字ではない", { guildId: "../users", name: "た" }],
  ])("受け付けない条件 %s", async (_, input) => {
    expect((await searchMembers(input)).isError).toBe(true);
    expect(discord.requests).toEqual([]);
  });
});

describe("Discord との通信", () => {
  const FOUND = { body: [] };
  const rateLimited = (retry_after: number) => ({ status: 429, body: { retry_after } });
  const indexNotReady = (retry_after: number) => ({ status: 202, body: { code: 110000, retry_after } });
  const listChannels = () => claude.callTool("list_channels", {});

  test("トークンを、Bot のトークンとして送る", async () => {
    discord.respond(FOUND);

    await listChannels();

    expect(discord.requests[0]!.authorization).toBe("Bot secret");
  });

  test("トークンがなければ、Discord に問い合わせずに伝える", async () => {
    claude = await TestMcpClient.connect("");

    const { isError, text } = await listChannels();

    expect(isError).toBe(true);
    expect(text).toContain("トークンが設定されていません");
    expect(discord.requests).toEqual([]);
  });

  test.each([
    ["回数制限：1 回", [rateLimited(3)], [3000]],
    ["回数制限：上限の 1 回前まで", repeat(MAX_ATTEMPTS - 1, rateLimited(3)), repeat(MAX_ATTEMPTS - 1, 3000)],
    ["検索の準備中：待つ秒数が 0 なら少し待つ", [indexNotReady(0)], [500]],
    ["検索の準備中：待つ秒数が最短より少し短い", [indexNotReady(0.499)], [500]],
    ["検索の準備中：待つ秒数が最短より少し長い", [indexNotReady(0.501)], [501]],
    ["準備中のあとに回数制限", [indexNotReady(2), rateLimited(1)], [2000, 1000]],
  ])("待ってから再試行する %s", async (_, waits, expectedMs) => {
    discord.respond(...waits, FOUND);

    expect((await listChannels()).isError).toBe(false);
    expect(discord.waitedMs).toEqual(expectedMs);
  });

  test("上限の回数まで試しても回数制限中なら、あきらめて伝える", async () => {
    discord.respond(...repeat(MAX_ATTEMPTS, rateLimited(3)));

    const { isError, text } = await listChannels();

    expect(isError).toBe(true);
    expect(text).toContain("時間をおいて");
    expect(discord.requests).toHaveLength(MAX_ATTEMPTS);
  });

  test.each([
    [400, "Invalid Form Body"],
    [401, "401: Unauthorized"],
    [403, "Missing Access"],
    [404, "Unknown Guild"],
    [500, "Internal Server Error"],
  ])("エラー %d は、再試行せずに内容を伝える", async (status, message) => {
    discord.respond({ status, body: { message } });

    const { isError, text } = await listChannels();

    expect(isError).toBe(true);
    expect(text).toContain(`（${status}）`);
    expect(text).toContain(message);
    expect(discord.requests).toHaveLength(1);
  });
});
