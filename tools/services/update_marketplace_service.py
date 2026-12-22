"""マーケットプレイスのエントリを、ビルドした zip に合わせて更新する。"""

from pathlib import Path

from clients.release_client.release_client import ReleaseClient
from plugins.packagers.plugin_packager.plugin_packager import PluginPackager
from repositories.marketplace_repository.marketplace_repository import MarketplaceRepository


class UpdateMarketplaceService:
    """全プラグインの zip を作り、中身が変わったプラグインのエントリを新しいバージョンに向ける。"""

    def __init__(self, packagers: list[PluginPackager], out_dir: Path, marketplace: MarketplaceRepository,
                 releases: ReleaseClient):
        """使う部品と zip の出力先を指定する。

        Args:
            packagers: プラグインごとの packager。
            out_dir: zip の出力先ディレクトリ。
            marketplace: マーケットプレイスのエントリ。
            releases: zip を置くリリース。
        """
        self.packagers = packagers
        self.out_dir = out_dir
        self.marketplace = marketplace
        self.releases = releases

    def execute(self) -> None:
        """中身が変わったプラグインのエントリを、新しいバージョンに向けて保存する。"""
        builds = [build for packager in self.packagers for build in packager.package(self.out_dir)]
        if all(self.marketplace.sha256(build.name) == build.sha256 for build in builds):
            print("中身が変わったプラグインはありません")
            return

        new_version = self.releases.new_tag()
        for build in sorted(builds, key=lambda build: build.name):
            changed = self.marketplace.sha256(build.name) != build.sha256
            # release は未公開のバージョンごとに Release を作るため、マージ時点で 1 つにまとめる
            if changed or self._is_waiting_for_release(build.name):
                self.marketplace.set_entry(build, new_version, self.releases.asset_url(new_version, build.zip_path))
                print(f"{build.name} を {new_version} に向けました")
        self.marketplace.save()

    def _is_waiting_for_release(self, name: str) -> bool:
        """エントリが未公開のバージョンを指しているかどうかを返す。

        Args:
            name: プラグイン名。

        Returns:
            未公開のバージョンを指していれば True。エントリや version がなければ False。
        """
        version = self.marketplace.version(name)
        return version is not None and not self.releases.exists(version)
