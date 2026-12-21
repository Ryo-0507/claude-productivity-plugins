"""github-readonly プラグインの OS 別 zip を作る。tools/marketplace.py が GithubReadonlyPluginBuilder を使う。"""

import asyncio
import hashlib
import io
import os
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import PaginatedRequestParams, Tool

from entities.plugin_build import PluginBuild
from entities.plugin_file import PluginFile
from interfaces.plugin_builder import IPluginBuilder
from plugin_zip import write_plugin_zip

REPO_ROOT = Path(__file__).resolve().parents[3]
PLUGIN_DIR = REPO_ROOT / "plugins" / "github-readonly"
VERSIONS_FILE = Path(__file__).resolve().parent / "versions.env"
BUNDLED_SOURCE_DIRS = ("skills", "hooks")

UPSTREAM_LICENSE_DIR = "licenses/github-mcp-server"

MCP_SERVER_NAME = "github"
MCP_SERVER_ARGS = [
    "stdio",
    "--read-only",
    # 上流の既定値が変わってもツールが増えないように明示する
    "--toolsets", "context,repos,issues,pull_requests",
    # 権限が足りないツールは上流が自動で隠す
    "--oauth-scopes", "repo,read:org",
    # push 権限のない人が書いたイシューやコメントを隠す（プロンプトインジェクション対策）
    "--lockdown-mode",
]
GITHUB_TOKEN_ENV_VARS = ("GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN")


@dataclass(frozen=True)
class Platform:
    """配布する OS ごとの設定。"""
    plugin_name: str
    description: str
    upstream_archive: str
    executable_name: str


PLATFORMS = [
    Platform(
        plugin_name="github-readonly-windows",
        description=f"【Windows用】GitHubのリポジトリを読み取り専用で参照する。",
        upstream_archive="github-mcp-server_Windows_x86_64.zip",
        executable_name="github-mcp-server.exe",
    ),
    Platform(
        plugin_name="github-readonly-mac-apple-silicon",
        description=f"【Mac・Appleシリコン用】GitHubのリポジトリを読み取り専用で参照する。",
        upstream_archive="github-mcp-server_Darwin_arm64.tar.gz",
        executable_name="github-mcp-server",
    ),
    Platform(
        plugin_name="github-readonly-mac-intel",
        description=f"【Mac・Intel用】GitHubのリポジトリを読み取り専用で参照する。",
        upstream_archive="github-mcp-server_Darwin_x86_64.tar.gz",
        executable_name="github-mcp-server",
    ),
]

CI_RUNNER_ARCHIVE = "github-mcp-server_Linux_x86_64.tar.gz"
CI_RUNNER_EXECUTABLE = "github-mcp-server"


def sha256(data: bytes) -> str:
    """sha256 を計算する。

    Args:
        data: 対象のバイト列。

    Returns:
        16 進数の sha256。
    """
    return hashlib.sha256(data).hexdigest()


class UpstreamRelease:
    """github-mcp-server の公式リリース 1 つ。取得したアーカイブはすべて検証してから返す。"""

    REPO = "github/github-mcp-server"
    SIGNER_WORKFLOW = f"{REPO}/.github/workflows/goreleaser.yml"

    def __init__(self, version: str, verify_attestations: bool):
        """公式のチェックサムを取得する。

        Args:
            version: リリースのタグ（例: v1.2.3）。
            verify_attestations: ビルド来歴の証明も検証するかどうか。
        """
        self.version = version
        self.verify_attestations = verify_attestations
        self.checksums = self._fetch_checksums()

    def fetch_archive(self, archive_name: str) -> dict[str, bytes]:
        """アーカイブを取得し、チェックサムとビルド来歴を検証して展開する。

        Args:
            archive_name: リリースに添付されたアーカイブのファイル名。

        Returns:
            {ファイル名: 中身}。ディレクトリ階層は捨てる。
        """
        data = self._download(archive_name)
        actual = sha256(data)
        if self.checksums.get(archive_name) != actual:
            raise SystemExit(f"{archive_name} のチェックサムが公式の値と一致しません（取得値: {actual}）")
        if self.verify_attestations:
            self._verify_attestation(archive_name, data)
        return self._extract_flat(archive_name, data)

    def fetch_third_party_licenses(self) -> dict[str, bytes]:
        """同梱ライブラリのライセンス一式を、リリースのタグから取得する。

        Returns:
            {リポジトリ内のパス: 中身}。
        """
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1",
                            "--branch", self.version, "--filter=blob:none", "--sparse",
                            f"https://github.com/{self.REPO}.git", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "sparse-checkout", "set", "--no-cone",
                            "/third-party/", "/third-party-licenses.*.md"], check=True)
            files: dict[str, bytes] = {}
            for path in sorted(repo.rglob("*")):
                relative = path.relative_to(repo)
                if path.is_file() and ".git" not in relative.parts:
                    files[relative.as_posix()] = path.read_bytes()
        if not any(name.startswith("third-party/") for name in files):
            raise SystemExit(f"{self.REPO} {self.version} に third-party ディレクトリがありません")
        return files

    def _download(self, asset_name: str) -> bytes:
        """リリースの添付ファイルをダウンロードする。

        Args:
            asset_name: 添付ファイル名。

        Returns:
            ファイルの中身。
        """
        url = f"https://github.com/{self.REPO}/releases/download/{self.version}/{asset_name}"
        with urllib.request.urlopen(url, timeout=120) as res:
            return res.read()

    def _fetch_checksums(self) -> dict[str, str]:
        """公式のチェックサムファイルを取得する。

        Returns:
            {ファイル名: sha256}。
        """
        text = self._download(f"github-mcp-server_{self.version.lstrip('v')}_checksums.txt").decode()
        checksums: dict[str, str] = {}
        for line in text.splitlines():
            if line.strip():
                digest, filename = line.split()
                checksums[filename] = digest
        return checksums

    def _verify_attestation(self, archive_name: str, data: bytes) -> None:
        """公式のリリース用ワークフローがビルドしたことを gh で検証する。

        Args:
            archive_name: アーカイブのファイル名。
            data: アーカイブの中身。
        """
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / archive_name
            path.write_bytes(data)
            subprocess.run(["gh", "attestation", "verify", str(path), "--repo", self.REPO,
                            "--signer-workflow", self.SIGNER_WORKFLOW,
                            "--source-ref", f"refs/tags/{self.version}", "--format", "json"],
                           check=True, stdout=subprocess.DEVNULL)
        print(f"{archive_name}: ビルド来歴の証明を確認しました（{self.SIGNER_WORKFLOW}, refs/tags/{self.version}）")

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


def list_mcp_tools_without_auth(executable: Path) -> list[Tool]:
    """GitHub のトークンを渡さずに MCP サーバーを起動し、提供されるツールをすべて取得する。

    Args:
        executable: github-mcp-server の実行ファイル。

    Returns:
        ツールの一覧。
    """
    env = {k: v for k, v in os.environ.items() if k not in GITHUB_TOKEN_ENV_VARS}
    server = StdioServerParameters(command=str(executable), args=MCP_SERVER_ARGS, env=env)
    return asyncio.run(_list_all_tools(server))


async def _list_all_tools(server: StdioServerParameters) -> list[Tool]:
    """MCP サーバーに接続し、ページをたどってツールをすべて取得する。

    Args:
        server: 起動する MCP サーバー。

    Returns:
        ツールの一覧。
    """
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            tools = list(result.tools)
            while result.next_cursor:
                result = await session.list_tools(params=PaginatedRequestParams(cursor=result.next_cursor))
                tools += result.tools
            return tools


def verify_all_tools_readonly(executable_data: bytes) -> None:
    """提供されるツールがすべて読み取り専用であることを確認する。1 つでも違えば終了する。

    Args:
        executable_data: CI ランナーで動く github-mcp-server の実行ファイルの中身。
    """
    with tempfile.TemporaryDirectory() as tmp:
        executable = Path(tmp) / "github-mcp-server"
        executable.write_bytes(executable_data)
        executable.chmod(0o755)
        tools = list_mcp_tools_without_auth(executable)

    print(f"github-mcp-server: {len(tools)} tools")
    if not tools:
        raise SystemExit("ツールが 1 つも提供されていません")
    writable = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    if writable:
        raise SystemExit(f"読み取り専用ではないツールが含まれています: {', '.join(writable)}")
    print("すべてのツールが読み取り専用です")


def plugin_files(platform: Platform, upstream: dict[str, bytes], third_party_licenses: dict[str, bytes],
                 plugin_dir: Path, repo_root: Path) -> dict[str, PluginFile]:
    """プラグインの zip に格納するファイルを集める。plugin.json は plugin_zip が加える。

    Args:
        platform: 対象の OS。
        upstream: その OS 用アーカイブを展開したもの。
        third_party_licenses: 同梱ライブラリのライセンス一式。
        plugin_dir: プラグインのディレクトリ。同梱するソースを読む。
        repo_root: リポジトリのルート。LICENSE を読む。

    Returns:
        {zip 内のパス: ファイル}。
    """
    files = {
        ".mcp.json": PluginFile.of_json({
            "mcpServers": {
                MCP_SERVER_NAME: {
                    "command": f"${{CLAUDE_PLUGIN_ROOT}}/mcp-server/{platform.executable_name}",
                    "args": MCP_SERVER_ARGS,
                },
            },
        }),
        f"mcp-server/{platform.executable_name}": PluginFile(upstream[platform.executable_name], executable=True),
        "LICENSE": PluginFile((repo_root / "LICENSE").read_bytes()),
        f"{UPSTREAM_LICENSE_DIR}/LICENSE": PluginFile(upstream["LICENSE"]),
    }
    for name, data in third_party_licenses.items():
        files[f"{UPSTREAM_LICENSE_DIR}/{name}"] = PluginFile(data)
    for directory in BUNDLED_SOURCE_DIRS:
        for path in sorted((plugin_dir / directory).rglob("*")):
            if path.is_file():
                files[path.relative_to(plugin_dir).as_posix()] = PluginFile(path.read_bytes())
    return files


def read_pinned_version(versions_file: Path) -> str:
    """versions.env から、同梱する github-mcp-server のバージョンを読む。

    Args:
        versions_file: versions.env のパス。

    Returns:
        リリースのタグ。
    """
    prefix = "GITHUB_MCP_SERVER_VERSION="
    for line in versions_file.read_text(encoding="utf-8").splitlines():
        if line.startswith(prefix):
            return line.removeprefix(prefix).strip()
    raise SystemExit("versions.env に GITHUB_MCP_SERVER_VERSION がありません")


class GithubReadonlyPluginBuilder(IPluginBuilder):
    """github-readonly プラグインの OS 別 zip を作る。"""

    def __init__(self, plugin_dir: Path = PLUGIN_DIR, repo_root: Path = REPO_ROOT,
                 versions_file: Path = VERSIONS_FILE):
        """ビルドに使うファイルの場所を指定する。

        Args:
            plugin_dir: 同梱するソースがあるプラグインのディレクトリ。
            repo_root: リポジトリのルート。
            versions_file: 同梱する github-mcp-server のバージョンを書いた versions.env。
        """
        self.plugin_dir = plugin_dir
        self.repo_root = repo_root
        self.versions_file = versions_file

    def build(self, out_dir: Path, verify_attestations: bool) -> list[PluginBuild]:
        """github-mcp-server を検証し、OS 別の zip を作る。

        Args:
            out_dir: zip の出力先ディレクトリ。
            verify_attestations: ビルド来歴の証明も検証するかどうか。

        Returns:
            OS ごとのビルド結果。
        """
        release = UpstreamRelease(read_pinned_version(self.versions_file), verify_attestations)
        verify_all_tools_readonly(release.fetch_archive(CI_RUNNER_ARCHIVE)[CI_RUNNER_EXECUTABLE])
        third_party_licenses = release.fetch_third_party_licenses()

        out_dir.mkdir(parents=True, exist_ok=True)
        builds: list[PluginBuild] = []
        for platform in PLATFORMS:
            upstream = release.fetch_archive(platform.upstream_archive)
            files = plugin_files(platform, upstream, third_party_licenses, self.plugin_dir, self.repo_root)
            zip_path = out_dir / f"{platform.plugin_name}.zip"
            platform_build = write_plugin_zip(zip_path, platform.plugin_name, platform.description, files)
            builds.append(platform_build)
            print(f"{zip_path.name}  sha256={platform_build.sha256}")
        return builds
