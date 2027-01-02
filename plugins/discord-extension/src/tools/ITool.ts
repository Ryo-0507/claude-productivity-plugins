import type { z } from "zod";

export interface ITool<Schema extends z.ZodType = z.ZodType> {
  readonly name: string;
  readonly description: string;
  readonly inputSchema: Schema;
  execute(input: z.output<Schema>): Promise<string>;
}
