"""Node.js の公式の配布物を調べるインターフェース。"""

from abc import ABC, abstractmethod


class NodeClientInterface(ABC):
    """Node.js の公式サイトとのやり取り。nodejs.org へのアクセスはすべてここを通す。"""

    @abstractmethod
    def archive_url(self, version: str, archive_name: str) -> str:
        """アーカイブのダウンロード URL を返す。

        Args:
            version: Node.js のバージョン。
            archive_name: アーカイブのファイル名。

        Returns:
            ダウンロード URL。
        """

    @abstractmethod
    def fetch_checksums(self, version: str) -> dict[str, str]:
        """公式のチェックサムを取得する。

        Args:
            version: Node.js のバージョン。

        Returns:
            {ファイル名: sha256}。
        """
