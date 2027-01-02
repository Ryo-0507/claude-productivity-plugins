import type { z } from "zod";

/** Claude に提供するツール。 */
export interface ITool<Schema extends z.ZodType = z.ZodType> {
  /** ツールの名前 */
  readonly name: string;
  /** Claude がツールを選ぶときに読む説明 */
  readonly description: string;
  /** 受け付ける引数の形式 */
  readonly inputSchema: Schema;

  /**
   * ツールを実行する。
   * @param input 形式を確認済みの引数
   * @returns Claude に返す文章
   */
  execute(input: z.output<Schema>): Promise<string>;
}
