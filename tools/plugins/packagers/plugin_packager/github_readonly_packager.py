"""github-readonly プラグインの OS 別 zip を作る。"""

import os
import tempfile
from pathlib import Path

from clients.mcp_server_client.i_mcp_server_client import IMcpServerClient
from clients.mcp_server_release_client.i_mcp_server_release_client import IMcpServerReleaseClient
from entities.platform import Platform
from entities.plugin_build import PluginBuild
from entities.plugin_file import PluginFile
from plugins.packagers.plugin_packager.i_plugin_packager import IPluginPackager
from repositories.plugin_zip_repository.i_plugin_zip_repository import IPluginZipRepository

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


class GithubReadonlyPackager(IPluginPackager):
    """github-readonly プラグインの OS 別 zip を作る。"""

    def __init__(self, release_client: IMcpServerReleaseClient, mcp_server_client: IMcpServerClient,
                 zip_repository: IPluginZipRepository, repo_root: Path):
        """使う部品と、ビルドに使うファイルの場所を指定する。

        Args:
            release_client: github-mcp-server の公式リリース。
            mcp_server_client: 読み取り専用かを確かめるため、github-mcp-server を起動する client。
            zip_repository: zip の保存先。
            repo_root: リポジトリのルート。同梱するソース・LICENSE・同梱バージョンを読む。
        """
        self.release_client = release_client
        self.mcp_server_client = mcp_server_client
        self.zip_repository = zip_repository
        self.repo_root = repo_root
        self.plugin_dir = repo_root / "plugins" / "github-readonly"
        self.versions_file = repo_root / "tools" / "plugins" / "versions" / "github_readonly.env"

    def package(self, out_dir: Path) -> list[PluginBuild]:
        """github-mcp-server を検証し、OS 別の zip を作る。

        Args:
            out_dir: zip の出力先ディレクトリ。

        Returns:
            OS ごとのビルド結果。
        """
        version = self._read_pinned_version()
        ci_runner_archive = self.release_client.fetch_archive(version, CI_RUNNER_ARCHIVE)
        self._verify_all_tools_readonly(ci_runner_archive[CI_RUNNER_EXECUTABLE])
        third_party_licenses = self.release_client.fetch_third_party_licenses(version)

        out_dir.mkdir(parents=True, exist_ok=True)
        builds: list[PluginBuild] = []
        for platform in PLATFORMS:
            upstream = self.release_client.fetch_archive(version, platform.upstream_archive)
            files = self._plugin_files(platform, upstream, third_party_licenses)
            zip_path = out_dir / f"{platform.plugin_name}.zip"
            platform_build = self.zip_repository.save(zip_path, platform.plugin_name, platform.description, files)
            builds.append(platform_build)
            print(f"{zip_path.name}  sha256={platform_build.sha256}")
        return builds

    def _read_pinned_version(self) -> str:
        """同梱する github-mcp-server のバージョンを読む。

        Returns:
            リリースのタグ。
        """
        prefix = "GITHUB_MCP_SERVER_VERSION="
        for line in self.versions_file.read_text(encoding="utf-8").splitlines():
            if line.startswith(prefix):
                return line.removeprefix(prefix).strip()
        raise SystemExit(f"{self.versions_file.name} に GITHUB_MCP_SERVER_VERSION がありません")

    def _verify_all_tools_readonly(self, executable_data: bytes) -> None:
        """GitHub のトークンを渡さずに起動し、提供されるツールがすべて読み取り専用であることを確認する。1 つでも違えば終了する。

        Args:
            executable_data: CI ランナーで動く github-mcp-server の実行ファイルの中身。
        """
        env = {k: v for k, v in os.environ.items() if k not in GITHUB_TOKEN_ENV_VARS}
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp) / "github-mcp-server"
            executable.write_bytes(executable_data)
            executable.chmod(0o755)
            tools = self.mcp_server_client.list_tools(executable, MCP_SERVER_ARGS, env)

        print(f"github-mcp-server: {len(tools)} tools")
        if not tools:
            raise SystemExit("ツールが 1 つも提供されていません")
        writable = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
        if writable:
            raise SystemExit(f"読み取り専用ではないツールが含まれています: {', '.join(writable)}")
        print("すべてのツールが読み取り専用です")

    def _plugin_files(self, platform: Platform, upstream: dict[str, bytes],
                      third_party_licenses: dict[str, bytes]) -> dict[str, PluginFile]:
        """プラグインの zip に格納するファイルを集める。plugin.json は zip の保存時に加わる。

        Args:
            platform: 対象の OS。
            upstream: その OS 用アーカイブを展開したもの。
            third_party_licenses: 同梱ライブラリのライセンス一式。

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
            f"mcp-server/{platform.executable_name}": PluginFile(upstream[platform.executable_name],
                                                                 executable=True),
            "LICENSE": PluginFile((self.repo_root / "LICENSE").read_bytes()),
            f"{UPSTREAM_LICENSE_DIR}/LICENSE": PluginFile(upstream["LICENSE"]),
        }
        for name, data in third_party_licenses.items():
            files[f"{UPSTREAM_LICENSE_DIR}/{name}"] = PluginFile(data)
        for directory in BUNDLED_SOURCE_DIRS:
            for path in sorted((self.plugin_dir / directory).rglob("*")):
                if path.is_file():
                    files[path.relative_to(self.plugin_dir).as_posix()] = PluginFile(path.read_bytes())
        return files
