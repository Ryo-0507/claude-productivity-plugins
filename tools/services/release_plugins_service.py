"""未公開のバージョンのリリースを公開する。"""

from pathlib import Path

from clients.release_client.release_client import ReleaseClient
from plugins.packagers.plugin_packager.plugin_packager import PluginPackager
from repositories.marketplace_repository.marketplace_repository import MarketplaceRepository


class ReleasePluginsService:
    """全プラグインの zip を作り、マーケットプレイスのエントリと一致すれば、未公開のバージョンを公開する。"""

    def __init__(self, packagers: list[PluginPackager], out_dir: Path, marketplace: MarketplaceRepository,
                 releases: ReleaseClient, target: str):
        """使う部品と、zip の出力先、タグを付けるコミットを指定する。

        Args:
            packagers: プラグインごとの packager。
            out_dir: zip の出力先ディレクトリ。
            marketplace: マーケットプレイスのエントリ。
            releases: zip を置くリリース。
            target: リリースのタグを付けるコミット。
        """
        self.packagers = packagers
        self.out_dir = out_dir
        self.marketplace = marketplace
        self.releases = releases
        self.target = target

    def execute(self) -> None:
        """エントリの sha256 がビルドした zip と一致すれば、未公開のバージョンを公開する。"""
        builds = [build for packager in self.packagers for build in packager.package(self.out_dir)]
        mismatched = sorted(build.name for build in builds if self.marketplace.sha256(build.name) != build.sha256)
        if mismatched:
            raise SystemExit(f"marketplace.json の sha256 がビルドした zip と一致しません: {', '.join(mismatched)}")

        zip_paths = [build.zip_path for build in builds]
        versions = {version for build in builds if (version := self.marketplace.version(build.name))}
        # 待機中のリリースの実行が取り消されると、未公開のバージョンが複数残ることがある
        for version in sorted(versions):
            if not self.releases.exists(version):
                self.releases.create(version, self.target, zip_paths)
