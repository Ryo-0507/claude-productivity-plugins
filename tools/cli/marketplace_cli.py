"""MCP プラグインをビルドし、marketplace.json の更新と GitHub Release の公開を行う。

tools ディレクトリで python3 -m cli.marketplace_cli として実行する。使う実装はこのファイルで組み立てる。
"""

import argparse
from pathlib import Path

from clients.mcp_server_client.stdio_mcp_server_client import StdioMcpServerClient
from clients.mcp_server_release_client.github_mcp_server_release_client import GithubMcpServerReleaseClient
from clients.release_client.github_releases_client import GithubReleasesClient
from plugins.packagers.plugin_packager.github_readonly_packager import GithubReadonlyPackager
from plugins.packagers.plugin_packager.i_plugin_packager import IPluginPackager
from repositories.marketplace_repository.marketplace_json_repository import MarketplaceJsonRepository
from repositories.plugin_zip_repository.reproducible_plugin_zip_repository import ReproduciblePluginZipRepository
from services.marketplace_service import MarketplaceService
from services.plugin_packaging_service import PluginPackagingService

REPO_ROOT = Path(__file__).resolve().parents[2]


def packagers(verify_attestations: bool) -> list[IPluginPackager]:
    """配布する全プラグインの packager を組み立てる。プラグインを追加したらここにも加える。

    Args:
        verify_attestations: ビルド来歴の証明も検証するかどうか。

    Returns:
        プラグインごとの packager。
    """
    zip_repository = ReproduciblePluginZipRepository()
    return [
        GithubReadonlyPackager(GithubMcpServerReleaseClient(verify_attestations), StdioMcpServerClient(),
                               zip_repository, REPO_ROOT),
    ]


def packaging_service(verify_attestations: bool) -> PluginPackagingService:
    """全プラグインの zip を dist に作る service を組み立てる。

    Args:
        verify_attestations: ビルド来歴の証明も検証するかどうか。

    Returns:
        組み立てた service。
    """
    return PluginPackagingService(packagers(verify_attestations), REPO_ROOT / "dist")


def marketplace_service(repo: str) -> MarketplaceService:
    """marketplace.json と GitHub Release を使う service を組み立てる。ビルド来歴の証明は必ず検証する。

    Args:
        repo: owner/repo 形式のリポジトリ名。

    Returns:
        組み立てた service。
    """
    return MarketplaceService(packaging_service(verify_attestations=True),
                              MarketplaceJsonRepository(REPO_ROOT / ".claude-plugin" / "marketplace.json"),
                              GithubReleasesClient(repo))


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
    if args.command == "build":
        packaging_service(verify_attestations=not args.skip_attestations).package_all()
    elif args.command == "update":
        marketplace_service(args.repo).update()
    else:
        marketplace_service(args.repo).release(args.target)


if __name__ == "__main__":
    main()
