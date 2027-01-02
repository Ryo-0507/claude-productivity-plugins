/** HTTP で API を呼び出すクライアント。 */
export interface IHttpClient {
  /**
   * GET リクエストを送る。
   * @param path API のパス（例：/users/@me/guilds）
   * @param params クエリパラメーター
   * @returns JSON を変換した応答の本文
   */
  get<Body>(path: string, params?: URLSearchParams): Promise<Body>;
}
