"""このリポジトリの GitHub Release を gh コマンドで操作する。"""

import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from clients.release_client.release_client import ReleaseClient


class GithubReleasesClient(ReleaseClient):
    """リポジトリの GitHub Release。gh コマンドで操作する。

    タグは JST の現在日時から YYYY.MM.DD-HHMM 形式で作る。公開済みかの確認で 404 以外のエラーが返ると終了する。
    """

    TAG_TIMEZONE = timezone(timedelta(hours=9))

    def __init__(self, repo: str):
        """操作するリポジトリを指定する。

        Args:
            repo: owner/repo 形式のリポジトリ名。
        """
        self.repo = repo

    def new_tag(self) -> str:
        return datetime.now(self.TAG_TIMEZONE).strftime("%Y.%m.%d-%H%M")

    def asset_url(self, tag: str, zip_path: Path) -> str:
        return f"https://github.com/{self.repo}/releases/download/{tag}/{zip_path.name}"

    def exists(self, tag: str) -> bool:
        result = subprocess.run(["gh", "api", f"repos/{self.repo}/releases/tags/{tag}", "--silent"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return True
        if "HTTP 404" in result.stderr:
            return False
        raise SystemExit(f"{tag} のリリースを確認できませんでした: {result.stderr.strip()}")

    def create(self, tag: str, target: str, zip_paths: list[Path]) -> None:
        subprocess.run(["gh", "release", "create", tag, *map(str, zip_paths), "--repo", self.repo,
                        "--target", target, "--title", tag, "--generate-notes"], check=True)
