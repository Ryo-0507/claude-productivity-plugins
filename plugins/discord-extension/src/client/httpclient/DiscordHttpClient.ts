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
    return this.readJson<Body>(await this.request("GET", `${path}?${params}`));
  }

  async post<Body>(path: string, body: object): Promise<Body> {
    return this.readJson<Body>(await this.request("POST", path, body));
  }

  async patch<Body>(path: string, body: object): Promise<Body> {
    return this.readJson<Body>(await this.request("PATCH", path, body));
  }

  async delete(path: string): Promise<void> {
    await this.request("DELETE", path);
  }

  private async request(method: string, path: string, body?: object): Promise<Response> {
    if (!this.token) {
      throw new Error("Discord の Bot のトークンが設定されていません");
    }
    for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
      const response = await this.send(method, path, body);
      if (!this.shouldRetry(response)) {
        return this.ensureOk(response);
      }
      if (attempt < MAX_ATTEMPTS) {
        await this.waitAsInstructed(response);
      }
    }
    throw new Error("Discord が検索の準備中か、回数制限中です。時間をおいて試してください");
  }

  private send(method: string, path: string, body?: object): Promise<Response> {
    return fetch(`${API_URL}${path}`, {
      method,
      headers: {
        Authorization: `Bot ${this.token}`,
        "User-Agent": USER_AGENT,
        "Content-Type": "application/json",
      },
      body: body && JSON.stringify(body),
    });
  }

  private shouldRetry({ status }: Response): boolean {
    return status === INDEX_NOT_READY || status === TOO_MANY_REQUESTS;
  }

  private async waitAsInstructed(response: Response): Promise<void> {
    const { retry_after } = (await response.json()) as { retry_after: number };
    await Bun.sleep(Math.max(retry_after, MIN_WAIT_SECONDS) * 1000);
  }

  private async ensureOk(response: Response): Promise<Response> {
    if (!response.ok) {
      throw new Error(`Discord API のエラー（${response.status}）：${await response.text()}`);
    }
    return response;
  }

  private async readJson<Body>(response: Response): Promise<Body> {
    return (await response.json()) as Body;
  }
}
