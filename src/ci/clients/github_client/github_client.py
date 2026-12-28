"""gh・git コマンドと HTTPS で GitHub のリポジトリとやり取りする。"""

import shutil
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from clients.github_client.github_client_interface import GithubClientInterface


class GithubClient(GithubClientInterface):
    """gh・git コマンドと HTTPS で GitHub のリポジトリとやり取りする。

    タグは JST の現在日時から YYYY.MM.DD-HHMM 形式で作る。公開済みかの確認で 404 以外のエラーが返ると終了する。
    """

    TAG_TIMEZONE = timezone(timedelta(hours=9))

    def __init__(self, repository: str):
        """やり取りするリポジトリを指定する。

        Args:
            repository: owner/repo 形式のリポジトリ名。
        """
        self._repository = repository

    def new_release_tag(self) -> str:
        return datetime.now(self.TAG_TIMEZONE).strftime("%Y.%m.%d-%H%M")

    def release_asset_url(self, tag: str, asset_name: str) -> str:
        return f"https://github.com/{self._repository}/releases/download/{tag}/{asset_name}"

    def release_exists(self, tag: str) -> bool:
        result = subprocess.run(["gh", "api", f"repos/{self._repository}/releases/tags/{tag}", "--silent"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return True
        if "HTTP 404" in result.stderr:
            return False
        raise SystemExit(f"{tag} のリリースを確認できませんでした: {result.stderr.strip()}")

    def create_release(self, tag: str, target: str, asset_paths: list[Path]) -> None:
        subprocess.run(["gh", "release", "create", tag, *map(str, asset_paths), "--repo", self._repository,
                        "--target", target, "--title", tag, "--generate-notes"], check=True)

    def download_release_asset(self, tag: str, asset_name: str) -> bytes:
        with urllib.request.urlopen(self.release_asset_url(tag, asset_name), timeout=120) as res:
            return res.read()

    def verify_release_asset_attestation(self, tag: str, asset_name: str, asset: bytes, workflow: str) -> None:
        signer_workflow = f"{self._repository}/{workflow}"
        source_ref = f"refs/tags/{tag}"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / asset_name
            path.write_bytes(asset)
            subprocess.run(["gh", "attestation", "verify", str(path), "--repo", self._repository,
                            "--signer-workflow", signer_workflow, "--source-ref", source_ref, "--format", "json"],
                           check=True, stdout=subprocess.DEVNULL)
        print(f"{asset_name}: ビルド来歴の証明を確認しました（{signer_workflow}, {source_ref}）")

    def download_files(self, tag: str, patterns: list[str], destination: Path) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "repo"
            subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1",
                            "--branch", tag, "--filter=blob:none", "--sparse",
                            f"https://github.com/{self._repository}.git", str(clone)], check=True)
            subprocess.run(["git", "-C", str(clone), "sparse-checkout", "set", "--no-cone", *patterns], check=True)
            shutil.copytree(clone, destination, ignore=shutil.ignore_patterns(".git"), dirs_exist_ok=True,
                            copy_function=shutil.copyfile)
