"""配布物の zip を置くリリースを操作するインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path


class IReleaseClient(ABC):
    """配布物の zip を置くリリース。タグごとに 1 つ作る。"""

    @abstractmethod
    def new_tag(self) -> str:
        """新しいリリースのタグを作る。

        Returns:
            タグ。
        """

    @abstractmethod
    def asset_url(self, tag: str, zip_path: Path) -> str:
        """リリースに添付した zip のダウンロード URL を返す。

        Args:
            tag: リリースのタグ。
            zip_path: 添付する zip。ファイル名だけを使う。

        Returns:
            ダウンロード URL。
        """

    @abstractmethod
    def exists(self, tag: str) -> bool:
        """リリースが公開済みかどうかを返す。

        Args:
            tag: リリースのタグ。

        Returns:
            公開済みなら True。
        """

    @abstractmethod
    def create(self, tag: str, target: str, zip_paths: list[Path]) -> None:
        """リリースを作成し、zip を添付する。

        Args:
            tag: リリースのタグ。
            target: タグを付けるコミット。
            zip_paths: 添付する zip。
        """
