"""このリポジトリの GitHub Release を gh コマンドで操作する。"""

import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from clients.release_client.i_release_client import IReleaseClient


class GithubReleasesClient(IReleaseClient):
    """リポジトリの GitHub Release。gh コマンドで操作する。"""

    TAG_TIMEZONE = timezone(timedelta(hours=9))

    def __init__(self, repo: str):
        """操作するリポジトリを指定する。

        Args:
            repo: owner/repo 形式のリポジトリ名。
        """
        self.repo = repo

    def new_tag(self) -> str:
        """現在の JST の日時からタグを作る。

        Returns:
            YYYY.MM.DD-HHMM 形式のタグ。
        """
        return datetime.now(self.TAG_TIMEZONE).strftime("%Y.%m.%d-%H%M")

    def asset_url(self, tag: str, zip_path: Path) -> str:
        """リリースに添付した zip のダウンロード URL を返す。

        Args:
            tag: リリースのタグ。
            zip_path: 添付する zip。ファイル名だけを使う。

        Returns:
            ダウンロード URL。
        """
        return f"https://github.com/{self.repo}/releases/download/{tag}/{zip_path.name}"

    def exists(self, tag: str) -> bool:
        """リリースが公開済みかどうかを返す。404 以外のエラーでは終了する。

        Args:
            tag: リリースのタグ。

        Returns:
            公開済みなら True。
        """
        result = subprocess.run(["gh", "api", f"repos/{self.repo}/releases/tags/{tag}", "--silent"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return True
        if "HTTP 404" in result.stderr:
            return False
        raise SystemExit(f"{tag} のリリースを確認できませんでした: {result.stderr.strip()}")

    def create(self, tag: str, target: str, zip_paths: list[Path]) -> None:
        """リリースを作成し、zip を添付する。

        Args:
            tag: リリースのタグ。
            target: タグを付けるコミット。
            zip_paths: 添付する zip。
        """
        subprocess.run(["gh", "release", "create", tag, *map(str, zip_paths), "--repo", self.repo,
                        "--target", target, "--title", tag, "--generate-notes"], check=True)
