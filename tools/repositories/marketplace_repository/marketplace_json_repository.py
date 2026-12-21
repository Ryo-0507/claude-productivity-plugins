"""マーケットプレイスのエントリを marketplace.json に読み書きする。"""

import json
from pathlib import Path
from typing import Any

from entities.plugin_build import PluginBuild
from repositories.marketplace_repository.i_marketplace_repository import IMarketplaceRepository


class MarketplaceJsonRepository(IMarketplaceRepository):
    """marketplace.json。書き換えていないエントリはそのまま保存する。"""

    def __init__(self, path: Path):
        """marketplace.json を読み込む。

        Args:
            path: marketplace.json のパス。
        """
        self.path = path
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.entries: dict[str, dict[str, Any]] = {entry["name"]: entry for entry in self.data["plugins"]}

    def sha256(self, name: str) -> str | None:
        """エントリが指す zip の sha256 を返す。

        Args:
            name: プラグイン名。

        Returns:
            sha256。エントリがなければ None。
        """
        return self.entries.get(name, {}).get("source", {}).get("sha256")

    def version(self, name: str) -> str | None:
        """エントリのバージョンを返す。zip を置いたリリースのタグと同じ値。

        Args:
            name: プラグイン名。

        Returns:
            バージョン。エントリや version がなければ None。
        """
        return self.entries.get(name, {}).get("version")

    def set_entry(self, build: PluginBuild, version: str, url: str) -> None:
        """エントリを、指定したバージョンの zip を指すように書き換える。save() するまで保存しない。

        Args:
            build: ビルド結果。
            version: 新しいバージョン（リリースのタグ）。
            url: zip のダウンロード URL。
        """
        self.entries[build.name] = {
            "name": build.name,
            "version": version,
            "description": build.description,
            "source": {"source": "archive", "url": url, "sha256": build.sha256},
        }

    def save(self) -> None:
        """marketplace.json に書き戻す。"""
        self.data["plugins"] = list(self.entries.values())
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
