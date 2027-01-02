export interface IHttpClient {
  get<Body>(path: string, params?: URLSearchParams): Promise<Body>;
}
