"""プラグインの配布物をビルドするインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path

from entities.plugin_build import PluginBuild


class IPluginBuilder(ABC):
    """プラグインの配布物をビルドする。tools/plugins/<プラグイン>/build.py に実装を 1 つ置く。

    tools/marketplace.py が引数なしでインスタンスを作り、build() を呼ぶ。
    """

    @abstractmethod
    def build(self, out_dir: Path, verify_attestations: bool) -> list[PluginBuild]:
        """上流の実行ファイルを検証してから、配布物の zip を作る。

        Args:
            out_dir: zip の出力先ディレクトリ。
            verify_attestations: ビルド来歴の証明も検証するかどうか。

        Returns:
            zip ごとのビルド結果。
        """
