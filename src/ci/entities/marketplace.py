"""marketplace.json を表す型。"""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ArchiveSource:
    """配布物の zip の置き場所。"""
    source: str
    url: str
    sha256: str


@dataclass(frozen=True)
class MarketplacePlugin:
    """プラグイン 1 つのエントリ。version は zip を置いたリリースのタグと同じ値。"""
    name: str
    version: str
    description: str
    source: ArchiveSource


@dataclass(frozen=True)
class LocalMarketplacePlugin:
    """このリポジトリのディレクトリをそのまま配信するプラグインのエントリ。source はリポジトリのルートからの相対パス。"""
    name: str
    description: str
    source: str


@dataclass
class Marketplace:
    """marketplace.json の全体。項目の並び順が、そのまま保存時の並び順になる。"""
    name: str
    owner: dict[str, Any]
    metadata: dict[str, Any]
    plugins: list[MarketplacePlugin | LocalMarketplacePlugin]

    @classmethod
    def load(cls, path: Path) -> "Marketplace":
        """marketplace.json を読み込む。保存時に消えてしまうため、定義していない項目があれば TypeError にする。

        Args:
            path: marketplace.json のパス。

        Returns:
            読み込んだマーケットプレイス。
        """
        data = json.loads(path.read_text(encoding="utf-8"))
        plugins = [LocalMarketplacePlugin(**plugin) if isinstance(plugin["source"], str)
                   else MarketplacePlugin(**{**plugin, "source": ArchiveSource(**plugin["source"])})
                   for plugin in data["plugins"]]
        return cls(**{**data, "plugins": plugins})

    def sha256_of(self, name: str) -> str | None:
        """エントリが指す zip の sha256 を返す。

        Args:
            name: プラグイン名。

        Returns:
            sha256。エントリがなければ None。
        """
        plugin = self._find(name)
        return plugin.source.sha256 if plugin else None

    def version_of(self, name: str) -> str | None:
        """エントリのバージョンを返す。

        Args:
            name: プラグイン名。

        Returns:
            バージョン。エントリがなければ None。
        """
        plugin = self._find(name)
        return plugin.version if plugin else None

    def set_plugin(self, plugin: MarketplacePlugin) -> None:
        """同じ名前のエントリを置き換える。なければ末尾に加える。

        Args:
            plugin: 新しいエントリ。
        """
        current = self._find(plugin.name)
        if current is None:
            self.plugins.append(plugin)
        else:
            self.plugins[self.plugins.index(current)] = plugin

    def save(self, path: Path) -> None:
        """marketplace.json に保存する。

        Args:
            path: marketplace.json のパス。
        """
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _find(self, name: str) -> MarketplacePlugin | None:
        """zip で配布するプラグインのエントリを、名前で探す。

        Args:
            name: プラグイン名。

        Returns:
            エントリ。なければ None。
        """
        return next((plugin for plugin in self.plugins
                     if isinstance(plugin, MarketplacePlugin) and plugin.name == name), None)
