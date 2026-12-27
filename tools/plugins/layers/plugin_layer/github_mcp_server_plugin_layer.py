"""github-mcp-server をプラグインに入れる。"""

import asyncio
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import PaginatedRequestParams, Tool

from plugins.layers.plugin_layer.plugin_layer import PluginLayer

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
CI_RUNNER_PLATFORM = "linux"


class GithubMcpServerPluginLayer(PluginLayer):
    """github-mcp-server の公式リリースから、実行ファイル・ライセンス・起動設定（.mcp.json）を書き出す。

    ダウンロードしたものは、公式のチェックサムとビルド来歴の証明（gh attestation）で検証してから使う。
    先に CI ランナー用の実行ファイルを起動し、提供されるツールがすべて読み取り専用であることを確かめる。
    """

    ARCHIVE_NAMES = {
        "windows": "github-mcp-server_Windows_x86_64.zip",
        "mac-apple-silicon": "github-mcp-server_Darwin_arm64.tar.gz",
        "mac-intel": "github-mcp-server_Darwin_x86_64.tar.gz",
        CI_RUNNER_PLATFORM: "github-mcp-server_Linux_x86_64.tar.gz",
    }
    EXECUTABLE_NAMES = {
        "windows": "github-mcp-server.exe",
        "mac-apple-silicon": "github-mcp-server",
        "mac-intel": "github-mcp-server",
        CI_RUNNER_PLATFORM: "github-mcp-server",
    }

    def __init__(self, repository: str, version: str, paths: list[str], platform: str):
        """同梱する github-mcp-server を指定する。

        Args:
            repository: 上流の owner/repo。
            version: 上流のリリースのタグ（例: v1.2.3）。
            paths: 上流のリポジトリから取得する、同梱ライブラリのライセンスのパス。git sparse-checkout のパターンで書く。
            platform: 配布先の OS。ARCHIVE_NAMES のキー。
        """
        self._repository = repository
        self._version = version
        self._paths = paths
        self._platform = platform

    def build(self, destination: Path) -> None:
        self._verify_readonly()

        files = self._fetch_verified_files(self.ARCHIVE_NAMES[self._platform])
        executable_name = self.EXECUTABLE_NAMES[self._platform]
        executable = destination / "mcp-server" / executable_name
        executable.parent.mkdir()
        self._write_executable(executable, files[executable_name])

        license_dir = destination / "licenses" / "github-mcp-server"
        license_dir.mkdir(parents=True)
        (license_dir / "LICENSE").write_bytes(files["LICENSE"])
        self._write_licenses(license_dir)
        self._write_mcp_json(destination)

    def _fetch_verified_files(self, archive_name: str) -> dict[str, bytes]:
        """リリースのアーカイブを取得し、検証して展開する。

        Args:
            archive_name: アーカイブのファイル名。

        Returns:
            {ファイル名: 中身}。
        """
        archive = self._download_archive(archive_name)
        self._verify_checksum(archive_name, archive)
        self._verify_attestation(archive_name, archive)
        return self._extract_archive(archive_name, archive)

    def _download_archive(self, archive_name: str) -> bytes:
        """リリースの添付ファイルをダウンロードする。

        Args:
            archive_name: 添付ファイル名。

        Returns:
            ファイルの中身。
        """
        url = f"https://github.com/{self._repository}/releases/download/{self._version}/{archive_name}"
        with urllib.request.urlopen(url, timeout=120) as res:
            return res.read()

    def _verify_checksum(self, archive_name: str, archive: bytes) -> None:
        """公式のチェックサムと照合する。一致しなければ終了する。

        Args:
            archive_name: アーカイブのファイル名。
            archive: アーカイブの中身。
        """
        checksums_name = f"github-mcp-server_{self._version.lstrip('v')}_checksums.txt"
        checksum_lines = self._download_archive(checksums_name).decode().splitlines()
        actual = hashlib.sha256(archive).hexdigest()
        if [actual, archive_name] not in [line.split() for line in checksum_lines]:
            raise SystemExit(f"{archive_name} のチェックサムが公式の値と一致しません（取得値: {actual}）")

    def _verify_attestation(self, archive_name: str, archive: bytes) -> None:
        """公式のリリース用ワークフローがビルドしたことを gh で検証する。

        Args:
            archive_name: アーカイブのファイル名。
            archive: アーカイブの中身。
        """
        signer_workflow = f"{self._repository}/.github/workflows/goreleaser.yml"
        source_ref = f"refs/tags/{self._version}"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / archive_name
            path.write_bytes(archive)
            subprocess.run(["gh", "attestation", "verify", str(path), "--repo", self._repository,
                            "--signer-workflow", signer_workflow, "--source-ref", source_ref, "--format", "json"],
                           check=True, stdout=subprocess.DEVNULL)
        print(f"{archive_name}: ビルド来歴の証明を確認しました（{signer_workflow}, {source_ref}）")

    @staticmethod
    def _extract_archive(archive_name: str, archive: bytes) -> dict[str, bytes]:
        """zip または tar.gz を展開する。

        Args:
            archive_name: 拡張子で形式を判定するためのファイル名。
            archive: アーカイブの中身。

        Returns:
            {ファイル名: 中身}。ディレクトリ階層は捨てる。
        """
        files: dict[str, bytes] = {}
        if archive_name.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(archive)) as zf:
                for info in zf.infolist():
                    if not info.is_dir():
                        files[Path(info.filename).name] = zf.read(info)
        else:
            with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tf:
                for member in tf.getmembers():
                    extracted = tf.extractfile(member) if member.isfile() else None
                    if extracted is not None:
                        files[Path(member.name).name] = extracted.read()
        return files

    @staticmethod
    def _write_executable(path: Path, data: bytes) -> None:
        """実行権限を付けてファイルを書き出す。

        Args:
            path: 出力先。
            data: 実行ファイルの中身。
        """
        path.write_bytes(data)
        path.chmod(0o755)

    def _write_licenses(self, destination: Path) -> None:
        """同梱ライブラリのライセンス一式を、上流のリポジトリから取得して書き出す。

        Args:
            destination: 出力先ディレクトリ。
        """
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1",
                            "--branch", self._version, "--filter=blob:none", "--sparse",
                            f"https://github.com/{self._repository}.git", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "sparse-checkout", "set", "--no-cone", *self._paths], check=True)
            if not (repo / "third-party").is_dir():
                raise SystemExit(f"{self._repository} {self._version} に third-party ディレクトリがありません")
            # 上流の実行権限は引き継がない
            shutil.copytree(repo, destination, ignore=shutil.ignore_patterns(".git"), dirs_exist_ok=True,
                            copy_function=shutil.copyfile)

    def _write_mcp_json(self, destination: Path) -> None:
        """Claude Code が github-mcp-server を起動するための .mcp.json を書き出す。

        Args:
            destination: プラグインのルートになるディレクトリ。
        """
        content = {
            "mcpServers": {
                MCP_SERVER_NAME: {
                    "command": f"${{CLAUDE_PLUGIN_ROOT}}/mcp-server/{self.EXECUTABLE_NAMES[self._platform]}",
                    "args": MCP_SERVER_ARGS,
                },
            },
        }
        (destination / ".mcp.json").write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")

    def _verify_readonly(self) -> None:
        """GitHub のトークンを渡さずに起動し、提供されるツールがすべて読み取り専用であることを確認する。1 つでも違えば終了する。"""
        files = self._fetch_verified_files(self.ARCHIVE_NAMES[CI_RUNNER_PLATFORM])
        executable_name = self.EXECUTABLE_NAMES[CI_RUNNER_PLATFORM]
        env = {k: v for k, v in os.environ.items() if k not in GITHUB_TOKEN_ENV_VARS}
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp) / executable_name
            self._write_executable(executable, files[executable_name])
            tools = asyncio.run(self._list_tools(
                StdioServerParameters(command=str(executable), args=MCP_SERVER_ARGS, env=env)))

        print(f"github-mcp-server: {len(tools)} tools")
        if not tools:
            raise SystemExit("ツールが 1 つも提供されていません")
        writable = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
        if writable:
            raise SystemExit(f"読み取り専用ではないツールが含まれています: {', '.join(writable)}")
        print("すべてのツールが読み取り専用です")

    @staticmethod
    async def _list_tools(server: StdioServerParameters) -> list[Tool]:
        """MCP サーバーを起動し、ページをたどってツールをすべて取得する。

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
