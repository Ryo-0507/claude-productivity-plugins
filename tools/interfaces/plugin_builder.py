"""プラグインの配布物をビルドするインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path

from entities.plugin_build import PluginBuild


class IPluginBuilder(ABC):
    """プラグインの配布物をビルドする。tools/plugins/<プラグイン>/build.py に実装を置く。

    継承したクラスは registry に登録され、tools/marketplace.py が引数なしでインスタンスを作って build() を呼ぶ。
    """

    registry: list[type["IPluginBuilder"]] = []

    def __init_subclass__(cls, **kwargs):
        """継承したクラスを registry に登録する。"""
        super().__init_subclass__(**kwargs)
        IPluginBuilder.registry.append(cls)

    @abstractmethod
    def build(self, out_dir: Path, verify_attestations: bool) -> list[PluginBuild]:
        """上流の実行ファイルを検証してから、配布物の zip を作る。

        Args:
            out_dir: zip の出力先ディレクトリ。
            verify_attestations: ビルド来歴の証明も検証するかどうか。

        Returns:
            zip ごとのビルド結果。
        """
