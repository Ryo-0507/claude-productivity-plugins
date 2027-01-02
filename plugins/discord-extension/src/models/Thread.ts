/** チャンネルのスレッド。フォーラムの投稿もスレッドになる。 */
export type Thread = {
  /** スレッドの ID */
  readonly id: string;
  /** スレッド名 */
  readonly name: string;
  /** Discord で開くためのリンク */
  readonly url: string;
};
