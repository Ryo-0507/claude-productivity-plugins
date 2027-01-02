import { z } from "zod";

export const discordId = z.string().regex(/^\d+$/);
