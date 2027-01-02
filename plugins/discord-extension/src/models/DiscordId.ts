import { z } from "zod";

/** Discord の ID（サーバー・チャンネル・メンバーなど）の形式。数字だけの文字列。 */
export const DiscordId = z.string().regex(/^\d+$/);
