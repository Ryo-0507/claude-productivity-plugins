"""MCP プラグインをビルドし、marketplace.json の更新と GitHub Release の公開を行う。

src/ci ディレクトリで python3 -m cli.marketplace_cli として実行する。使う実装はこのファイルで組み立てる。
"""

import argparse
from pathlib import Path

from clients.release_client.github_releases_client import GithubReleasesClient
from entities.plugin_settings import PluginSettings
from plugins.layers.plugin_layer.github_mcp_server_plugin_layer import GithubMcpServerPluginLayer
from plugins.layers.plugin_layer.local_plugin_layer import LocalPluginLayer
from plugins.packagers.plugin_packager.layered_plugin_packager import LayeredPluginPackager
from plugins.packagers.plugin_packager.plugin_packager import PluginPackager
from services.github_release_service import GithubReleaseService
from services.update_marketplace_service import UpdateMarketplaceService

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = REPO_ROOT / "dist"
MARKETPLACE_JSON = REPO_ROOT / ".claude-plugin" / "marketplace.json"
PLUGINS_TOML = REPO_ROOT / "src" / "ci" / "plugins" / "plugins.toml"
GITHUB_MCP_LICENSE_PATHS = ["/third-party/", "/third-party-licenses.*.md"]


def parse_args() -> argparse.Namespace:
    """コマンドライン引数を読む。

    Returns:
        読んだ引数。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    update_parser = sub.add_parser("update", help="中身が変わったプラグインのエントリを新しいバージョンに向ける")
    update_parser.add_argument("--repo", required=True, help="owner/repo")

    release_parser = sub.add_parser("release", help="未公開のバージョンを GitHub Release に公開する")
    release_parser.add_argument("--repo", required=True, help="owner/repo")
    release_parser.add_argument("--target", required=True, help="リリースのタグを付けるコミット")

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = PluginSettings.load(PLUGINS_TOML)

    github = settings.mcp_servers["github"]
    windows = github.plugins["windows"]
    mac_apple_silicon = github.plugins["mac-apple-silicon"]
    mac_intel = github.plugins["mac-intel"]
    github_local_layer = LocalPluginLayer(REPO_ROOT / github.local_path, REPO_ROOT / settings.license_path)

    packagers: list[PluginPackager] = [
        LayeredPluginPackager(
            windows.name,
            windows.description,
            github_local_layer,
            GithubMcpServerPluginLayer(github.repository, github.version, GITHUB_MCP_LICENSE_PATHS, "windows"),
        ),
        LayeredPluginPackager(
            mac_apple_silicon.name,
            mac_apple_silicon.description,
            github_local_layer,
            GithubMcpServerPluginLayer(github.repository, github.version, GITHUB_MCP_LICENSE_PATHS,
                                       "mac-apple-silicon"),
        ),
        LayeredPluginPackager(
            mac_intel.name,
            mac_intel.description,
            github_local_layer,
            GithubMcpServerPluginLayer(github.repository, github.version, GITHUB_MCP_LICENSE_PATHS, "mac-intel"),
        ),
    ]
    release_client = GithubReleasesClient(args.repo)

    if args.command == "update":
        UpdateMarketplaceService(*packagers, marketplace_path=MARKETPLACE_JSON, release_client=release_client,
                                 out_dir=OUT_DIR).run()
    else:
        GithubReleaseService(*packagers, marketplace_path=MARKETPLACE_JSON, release_client=release_client,
                             out_dir=OUT_DIR, target=args.target).run()


if __name__ == "__main__":
    main()
