"""マーケットプレイスのエントリを更新し、リリースを公開する。"""

from collections.abc import Iterable

from clients.release_client.i_release_client import IReleaseClient
from entities.plugin_build import PluginBuild
from repositories.marketplace_repository.i_marketplace_repository import IMarketplaceRepository
from services.plugin_packaging_service import PluginPackagingService


class MarketplaceService:
    """ビルドした zip とマーケットプレイスのエントリを照合し、エントリの更新やリリースの公開を行う。"""

    def __init__(self, packaging: PluginPackagingService, marketplace: IMarketplaceRepository,
                 releases: IReleaseClient):
        """使う部品を指定する。

        Args:
            packaging: 全プラグインの zip を作る service。
            marketplace: マーケットプレイスのエントリ。
            releases: zip を置くリリース。
        """
        self.packaging = packaging
        self.marketplace = marketplace
        self.releases = releases

    def update(self) -> None:
        """中身が変わったプラグインのエントリを、新しいバージョンに向けて保存する。"""
        builds = self.packaging.package_all()
        changed = self._changed_plugins(builds)
        if not changed:
            print("中身が変わったプラグインはありません")
            return

        # release は未公開のバージョンごとに Release を作るため、マージ時点で 1 つにまとめる
        unreleased_versions = self._unreleased(self._versions(builds.keys()))
        waiting_for_release = {name for name in builds if self.marketplace.version(name) in unreleased_versions}

        version = self.releases.new_tag()
        for name in sorted(changed | waiting_for_release):
            build = builds[name]
            self.marketplace.set_entry(build, version, self.releases.asset_url(version, build.zip_path))
            print(f"{name} を {version} に向けました")
        self.marketplace.save()

    def release(self, target: str) -> None:
        """エントリの sha256 がビルドした zip と一致すれば、未公開のバージョンを公開する。

        Args:
            target: リリースのタグを付けるコミット。
        """
        builds = self.packaging.package_all()
        changed = self._changed_plugins(builds)
        if changed:
            raise SystemExit(f"marketplace.json の sha256 がビルドした zip と一致しません: {', '.join(sorted(changed))}")

        zip_paths = [build.zip_path for build in builds.values()]
        # 待機中のリリースの実行が取り消されると、未公開のバージョンが複数残ることがある
        for version in sorted(self._unreleased(self._versions(builds.keys()))):
            self.releases.create(version, target, zip_paths)

    def _changed_plugins(self, builds: dict[str, PluginBuild]) -> set[str]:
        """ビルドした zip の sha256 がエントリと異なるプラグインを返す。

        Args:
            builds: {プラグイン名: PluginBuild}。

        Returns:
            プラグイン名の集合。エントリがないプラグインも含む。
        """
        return {name for name, build in builds.items() if self.marketplace.sha256(name) != build.sha256}

    def _versions(self, names: Iterable[str]) -> set[str]:
        """指定したプラグインのバージョンを集める。

        Args:
            names: プラグイン名。

        Returns:
            バージョンの集合。
        """
        return {version for name in names if (version := self.marketplace.version(name))}

    def _unreleased(self, tags: set[str]) -> set[str]:
        """まだリリースがないタグを返す。

        Args:
            tags: 確認するタグ。

        Returns:
            未公開のタグの集合。
        """
        return {tag for tag in tags if not self.releases.exists(tag)}
