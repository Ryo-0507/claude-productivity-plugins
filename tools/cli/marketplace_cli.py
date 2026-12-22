"""MCP プラグインをビルドし、marketplace.json の更新と GitHub Release の公開を行う。

tools ディレクトリで python3 -m cli.marketplace_cli として実行する。使う実装はこのファイルで組み立てる。
"""

import argparse
from pathlib import Path

from clients.mcp_server_client.stdio_mcp_server_client import StdioMcpServerClient
from clients.mcp_server_release_client.github_mcp_server_release_client import GithubMcpServerReleaseClient
from clients.release_client.github_releases_client import GithubReleasesClient
from plugins.packagers.plugin_packager.github_readonly_packager import GithubReadonlyPackager
from plugins.packagers.plugin_packager.plugin_packager import PluginPackager
from repositories.marketplace_repository.json_marketplace_repository import JsonMarketplaceRepository
from repositories.plugin_zip_repository.reproducible_plugin_zip_repository import ReproduciblePluginZipRepository
from services.build_plugins_service import BuildPluginsService
from services.release_plugins_service import ReleasePluginsService
from services.update_marketplace_service import UpdateMarketplaceService

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "dist"
MARKETPLACE_JSON = REPO_ROOT / ".claude-plugin" / "marketplace.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    build_parser = sub.add_parser("build", help="全プラグインをビルドし、dist に zip を作る（手元での確認用）")
    build_parser.add_argument("--skip-attestations", action="store_true",
                              help="ビルド来歴の証明の検証を省く（gh にログインしていない手元での確認用）")

    update_parser = sub.add_parser("update", help="中身が変わったプラグインのエントリを新しいバージョンに向ける")
    update_parser.add_argument("--repo", required=True, help="owner/repo")

    release_parser = sub.add_parser("release", help="未公開のバージョンを GitHub Release に公開する")
    release_parser.add_argument("--repo", required=True, help="owner/repo")
    release_parser.add_argument("--target", required=True, help="リリースのタグを付けるコミット")

    args = parser.parse_args()
    # 検証を省けるのは build だけ。update と release では必ず検証する
    verify_attestations = not (args.command == "build" and args.skip_attestations)
    # プラグインを追加したら、ここに packager を加える
    packagers: list[PluginPackager] = [
        GithubReadonlyPackager(GithubMcpServerReleaseClient(verify_attestations), StdioMcpServerClient(),
                               ReproduciblePluginZipRepository(), REPO_ROOT),
    ]

    if args.command == "build":
        BuildPluginsService(packagers, OUT_DIR).execute()
    elif args.command == "update":
        UpdateMarketplaceService(packagers, OUT_DIR, JsonMarketplaceRepository(MARKETPLACE_JSON),
                                 GithubReleasesClient(args.repo)).execute()
    else:
        ReleasePluginsService(packagers, OUT_DIR, JsonMarketplaceRepository(MARKETPLACE_JSON),
                              GithubReleasesClient(args.repo), args.target).execute()


if __name__ == "__main__":
    main()
