"""github-mcp-server の公式リリースから、検証済みのファイルを取得する。"""

import hashlib
import io
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from clients.mcp_server_release_client.i_mcp_server_release_client import IMcpServerReleaseClient


def sha256(data: bytes) -> str:
    """sha256 を計算する。

    Args:
        data: 対象のバイト列。

    Returns:
        16 進数の sha256。
    """
    return hashlib.sha256(data).hexdigest()


class GithubMcpServerReleaseClient(IMcpServerReleaseClient):
    """github-mcp-server の公式リリース。取得したアーカイブはすべて検証してから返す。"""

    REPO = "github/github-mcp-server"
    SIGNER_WORKFLOW = f"{REPO}/.github/workflows/goreleaser.yml"

    def __init__(self, verify_attestations: bool):
        """検証の内容を指定する。

        Args:
            verify_attestations: ビルド来歴の証明も検証するかどうか。
        """
        self.verify_attestations = verify_attestations
        self._checksums: dict[str, dict[str, str]] = {}

    def fetch_archive(self, version: str, archive_name: str) -> dict[str, bytes]:
        """アーカイブを取得し、チェックサムとビルド来歴を検証して展開する。

        Args:
            version: リリースのタグ（例: v1.2.3）。
            archive_name: リリースに添付されたアーカイブのファイル名。

        Returns:
            {ファイル名: 中身}。ディレクトリ階層は捨てる。
        """
        data = self._download(version, archive_name)
        actual = sha256(data)
        if self._official_checksums(version).get(archive_name) != actual:
            raise SystemExit(f"{archive_name} のチェックサムが公式の値と一致しません（取得値: {actual}）")
        if self.verify_attestations:
            self._verify_attestation(version, archive_name, data)
        return self._extract_flat(archive_name, data)

    def fetch_third_party_licenses(self, version: str) -> dict[str, bytes]:
        """同梱ライブラリのライセンス一式を、リリースのタグから取得する。

        Args:
            version: リリースのタグ（例: v1.2.3）。

        Returns:
            {リポジトリ内のパス: 中身}。
        """
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1",
                            "--branch", version, "--filter=blob:none", "--sparse",
                            f"https://github.com/{self.REPO}.git", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "sparse-checkout", "set", "--no-cone",
                            "/third-party/", "/third-party-licenses.*.md"], check=True)
            files: dict[str, bytes] = {}
            for path in sorted(repo.rglob("*")):
                relative = path.relative_to(repo)
                if path.is_file() and ".git" not in relative.parts:
                    files[relative.as_posix()] = path.read_bytes()
        if not any(name.startswith("third-party/") for name in files):
            raise SystemExit(f"{self.REPO} {version} に third-party ディレクトリがありません")
        return files

    def _download(self, version: str, asset_name: str) -> bytes:
        """リリースの添付ファイルをダウンロードする。

        Args:
            version: リリースのタグ。
            asset_name: 添付ファイル名。

        Returns:
            ファイルの中身。
        """
        url = f"https://github.com/{self.REPO}/releases/download/{version}/{asset_name}"
        with urllib.request.urlopen(url, timeout=120) as res:
            return res.read()

    def _official_checksums(self, version: str) -> dict[str, str]:
        """公式のチェックサムファイルを取得する。バージョンごとに 1 回だけ取得する。

        Args:
            version: リリースのタグ。

        Returns:
            {ファイル名: sha256}。
        """
        if version not in self._checksums:
            text = self._download(version, f"github-mcp-server_{version.lstrip('v')}_checksums.txt").decode()
            checksums: dict[str, str] = {}
            for line in text.splitlines():
                if line.strip():
                    digest, filename = line.split()
                    checksums[filename] = digest
            self._checksums[version] = checksums
        return self._checksums[version]

    def _verify_attestation(self, version: str, archive_name: str, data: bytes) -> None:
        """公式のリリース用ワークフローがビルドしたことを gh で検証する。

        Args:
            version: リリースのタグ。
            archive_name: アーカイブのファイル名。
            data: アーカイブの中身。
        """
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / archive_name
            path.write_bytes(data)
            subprocess.run(["gh", "attestation", "verify", str(path), "--repo", self.REPO,
                            "--signer-workflow", self.SIGNER_WORKFLOW,
                            "--source-ref", f"refs/tags/{version}", "--format", "json"],
                           check=True, stdout=subprocess.DEVNULL)
        print(f"{archive_name}: ビルド来歴の証明を確認しました（{self.SIGNER_WORKFLOW}, refs/tags/{version}）")

    @staticmethod
    def _extract_flat(archive_name: str, data: bytes) -> dict[str, bytes]:
        """zip または tar.gz を展開する。

        Args:
            archive_name: 拡張子で形式を判定するためのファイル名。
            data: アーカイブの中身。

        Returns:
            {ファイル名: 中身}。ディレクトリ階層は捨てる。
        """
        files: dict[str, bytes] = {}
        if archive_name.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                for info in zf.infolist():
                    if not info.is_dir():
                        files[Path(info.filename).name] = zf.read(info)
        else:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
                for member in tf.getmembers():
                    extracted = tf.extractfile(member) if member.isfile() else None
                    if extracted is not None:
                        files[Path(member.name).name] = extracted.read()
        return files
