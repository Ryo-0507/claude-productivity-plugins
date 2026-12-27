"""marketplace.json を、ビルドした zip に合わせて更新する。"""

from pathlib import Path

from clients.release_client.release_client import ReleaseClient
from entities.marketplace import ArchiveSource, Marketplace, MarketplacePlugin
from entities.plugin_build import PluginBuild
from plugins.packagers.plugin_packager.plugin_packager import PluginPackager


class UpdateMarketplaceService:
    """全プラグインの zip を作り、中身が変わったプラグインのエントリを新しいバージョンに向ける。"""

    def __init__(self, *packagers: PluginPackager, marketplace_path: Path, release_client: ReleaseClient,
                 out_dir: Path):
        """使う部品と、読み書きする場所を指定する。

        Args:
            packagers: 配布するプラグインごとの packager。
            marketplace_path: marketplace.json のパス。
            release_client: zip を置くリリース。
            out_dir: zip の出力先ディレクトリ。
        """
        self._packagers = packagers
        self._marketplace_path = marketplace_path
        self._release_client = release_client
        self._out_dir = out_dir

    def run(self) -> None:
        """中身が変わったプラグインのエントリを、新しいバージョンに向けて保存する。"""
        marketplace = Marketplace.load(self._marketplace_path)
        builds = [packager.build_plugin(self._out_dir) for packager in self._packagers]
        if not any(self._is_changed(marketplace, build) for build in builds):
            print("中身が変わったプラグインはありません")
            return

        new_tag = self._release_client.new_tag()
        for build in builds:
            # release は未公開のバージョンごとに Release を作るため、マージ時点で 1 つにまとめる
            if self._is_changed(marketplace, build) or self._is_waiting_for_release(marketplace, build):
                marketplace.set_plugin(self._to_marketplace_plugin(build, new_tag))
                print(f"{build.name} を {new_tag} に向けました")
        marketplace.save(self._marketplace_path)

    @staticmethod
    def _is_changed(marketplace: Marketplace, build: PluginBuild) -> bool:
        """ビルドした zip の中身が、エントリの指す zip と違うかどうかを返す。

        Args:
            marketplace: 比較するマーケットプレイス。
            build: ビルド結果。

        Returns:
            違えば True。エントリがないときも True。
        """
        return marketplace.sha256_of(build.name) != build.sha256

    def _is_waiting_for_release(self, marketplace: Marketplace, build: PluginBuild) -> bool:
        """エントリが未公開のバージョンを指しているかどうかを返す。

        Args:
            marketplace: エントリを探すマーケットプレイス。
            build: ビルド結果。

        Returns:
            未公開のバージョンを指していれば True。エントリがなければ False。
        """
        version = marketplace.version_of(build.name)
        return version is not None and not self._release_client.exists(version)

    def _to_marketplace_plugin(self, build: PluginBuild, tag: str) -> MarketplacePlugin:
        """ビルド結果から、指定したリリースの zip を指すエントリを作る。

        Args:
            build: ビルド結果。
            tag: zip を置くリリースのタグ。

        Returns:
            マーケットプレイスのエントリ。
        """
        return MarketplacePlugin(
            name=build.name,
            version=tag,
            description=build.description,
            source=ArchiveSource(
                source="archive",
                url=self._release_client.asset_url(tag, build.zip_path),
                sha256=build.sha256,
            ),
        )
