import type { IHttpClient } from "./IHttpClient.ts";

const API_URL = "https://discord.com/api/v10";
const USER_AGENT = "DiscordBot (https://github.com/Ryo-0507/claude-productivity-plugins, 1.0.0)";
const MAX_ATTEMPTS = 5;
const MIN_WAIT_SECONDS = 0.5;

const INDEX_NOT_READY = 202;
const TOO_MANY_REQUESTS = 429;

export class DiscordHttpClient implements IHttpClient {
  constructor(private readonly token: string) {}

  async get<Body>(path: string, params = new URLSearchParams()): Promise<Body> {
    if (!this.token) {
      throw new Error("Discord の Bot のトークンが設定されていません");
    }
    for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
      const response = await this.send(`${API_URL}${path}?${params}`);
      if (!this.shouldRetry(response)) {
        return this.readBody<Body>(response);
      }
      if (attempt < MAX_ATTEMPTS) {
        await this.waitAsInstructed(response);
      }
    }
    throw new Error("Discord が検索の準備中か、回数制限中です。時間をおいて試してください");
  }

  private send(url: string): Promise<Response> {
    return fetch(url, { headers: { Authorization: `Bot ${this.token}`, "User-Agent": USER_AGENT } });
  }

  private shouldRetry({ status }: Response): boolean {
    return status === INDEX_NOT_READY || status === TOO_MANY_REQUESTS;
  }

  private async waitAsInstructed(response: Response): Promise<void> {
    const { retry_after } = (await response.json()) as { retry_after: number };
    await Bun.sleep(Math.max(retry_after, MIN_WAIT_SECONDS) * 1000);
  }

  private async readBody<Body>(response: Response): Promise<Body> {
    if (!response.ok) {
      throw new Error(`Discord API のエラー（${response.status}）：${await response.text()}`);
    }
    return (await response.json()) as Body;
  }
}
