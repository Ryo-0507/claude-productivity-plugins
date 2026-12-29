"""MCP プラグインをビルドし、marketplace.json の更新と GitHub Release の公開を行う。

src/ci ディレクトリで python3 -m cli.marketplace_cli として実行する。使う実装はこのファイルで組み立てる。
"""

import argparse
from pathlib import Path

from clients.github_client.github_client import GithubClient
from clients.node_client.node_client import NodeClient
from clients.npm_client.npm_client import NpmClient
from entities.marketplace import Marketplace
from entities.plugin_settings import PluginSettings
from plugins.layers.plugin_layer.github_mcp_server_plugin_layer import GithubMcpServerPluginLayer
from plugins.layers.plugin_layer.local_plugin_layer import LocalPluginLayer
from plugins.packagers.plugin_packager.layered_plugin_packager import LayeredPluginPackager
from plugins.packagers.plugin_packager.plugin_packager_interface import PluginPackagerInterface
from services.github_release_service import GithubReleaseService
from services.update_chatwork_assets_service import UpdateChatworkAssetsService
from services.update_marketplace_service import UpdateMarketplaceService

REPO_ROOT = Path(__file__).resolve().parents[3]
PLUGINS_TOML = REPO_ROOT / "src" / "ci" / "plugins.toml"


def parse_args() -> argparse.Namespace:
    """コマンドライン引数を読む。

    Returns:
        読んだ引数。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    update_parser = sub.add_parser("update", help="取得するファイルの一覧と、中身が変わったプラグインのエントリを更新する")
    update_parser.add_argument("--repo", required=True, help="owner/repo")

    release_parser = sub.add_parser("release", help="未公開のバージョンを GitHub Release に公開する")
    release_parser.add_argument("--repo", required=True, help="owner/repo")
    release_parser.add_argument("--target", required=True, help="リリースのタグを付けるコミット")

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = PluginSettings.load(PLUGINS_TOML)

    github_local_layer = LocalPluginLayer(REPO_ROOT / settings.mcp_servers.github.local_path,
                                          REPO_ROOT / settings.license_path)
    github_mcp_server_client = GithubClient(settings.mcp_servers.github.repository)
    packagers: list[PluginPackagerInterface] = [
        LayeredPluginPackager(
            settings.mcp_servers.github.plugins.windows.name,
            settings.mcp_servers.github.plugins.windows.description,
            github_local_layer,
            GithubMcpServerPluginLayer(
                github_mcp_server_client,
                settings.mcp_servers.github.version,
                settings.mcp_servers.github.upstream_license_paths,
                "windows",
            ),
        ),
        LayeredPluginPackager(
            settings.mcp_servers.github.plugins.mac_apple_silicon.name,
            settings.mcp_servers.github.plugins.mac_apple_silicon.description,
            github_local_layer,
            GithubMcpServerPluginLayer(
                github_mcp_server_client,
                settings.mcp_servers.github.version,
                settings.mcp_servers.github.upstream_license_paths,
                "mac_apple_silicon",
            ),
        ),
        LayeredPluginPackager(
            settings.mcp_servers.github.plugins.mac_intel.name,
            settings.mcp_servers.github.plugins.mac_intel.description,
            github_local_layer,
            GithubMcpServerPluginLayer(
                github_mcp_server_client,
                settings.mcp_servers.github.version,
                settings.mcp_servers.github.upstream_license_paths,
                "mac_intel",
            ),
        ),
    ]

    marketplace_path = REPO_ROOT / settings.marketplace_path
    marketplace = Marketplace.load(marketplace_path)
    github_client = GithubClient(args.repo)
    out_dir = REPO_ROOT / settings.out_dir

    if args.command == "update":
        chatwork = settings.mcp_servers.chatwork
        UpdateChatworkAssetsService(npm_client=NpmClient(chatwork.package, chatwork.repository),
                                    node_client=NodeClient(), version=chatwork.version,
                                    node_version=chatwork.node.version,
                                    assets_path=REPO_ROOT / chatwork.assets_path).run()
        UpdateMarketplaceService(*packagers, marketplace=marketplace, marketplace_path=marketplace_path,
                                 github_client=github_client, out_dir=out_dir).run()
    elif args.command == "release":
        GithubReleaseService(*packagers, marketplace=marketplace, github_client=github_client, out_dir=out_dir,
                             target=args.target).run()
    else:
        raise ValueError(f"未対応のコマンドです: {args.command}")


if __name__ == "__main__":
    main()
