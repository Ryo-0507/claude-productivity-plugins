const originalFetch = globalThis.fetch;
const redirect = (url: string, init?: RequestInit) =>
  originalFetch(url.replace("https://discord.com", process.env.FAKE_DISCORD_URL!), init);

globalThis.fetch = redirect as typeof fetch;
