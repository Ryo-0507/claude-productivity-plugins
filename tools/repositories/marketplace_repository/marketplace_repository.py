"""マーケットプレイスのエントリを読み書きするインターフェース。"""

from abc import ABC, abstractmethod

from entities.plugin_build import PluginBuild


class IMarketplaceRepository(ABC):
    """マーケットプレイスのエントリ。プラグイン 1 つにつき 1 件。"""

    @abstractmethod
    def sha256(self, name: str) -> str | None:
        """エントリが指す zip の sha256 を返す。

        Args:
            name: プラグイン名。

        Returns:
            sha256。エントリがなければ None。
        """

    @abstractmethod
    def version(self, name: str) -> str | None:
        """エントリのバージョンを返す。zip を置いたリリースのタグと同じ値。

        Args:
            name: プラグイン名。

        Returns:
            バージョン。エントリや version がなければ None。
        """

    @abstractmethod
    def set_entry(self, build: PluginBuild, version: str, url: str) -> None:
        """エントリを、指定したバージョンの zip を指すように書き換える。save() するまで保存しない。

        Args:
            build: ビルド結果。
            version: 新しいバージョン（リリースのタグ）。
            url: zip のダウンロード URL。
        """

    @abstractmethod
    def save(self) -> None:
        """書き換えたエントリを保存する。"""
