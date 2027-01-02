/** チャンネルに投稿されたメッセージ。 */
export type Message = {
  /** メッセージの ID */
  readonly id: string;
  /** 本文。添付ファイルだけの場合などは空 */
  readonly content: string;
  /** 投稿者の表示名 */
  readonly authorName: string;
  /** 投稿日時 */
  readonly postedAt: Date;
  /** Discord で開くためのリンク */
  readonly url: string;
};

export function formatMessage({ authorName, postedAt, url, content }: Message): string {
  return `${authorName} ${postedAt.toISOString()} ${url}\n${content || "（本文なし）"}`;
}
