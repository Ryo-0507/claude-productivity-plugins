"""同梱する MCP サーバーの公式リリースから、検証済みのファイルを取得するインターフェース。"""

from abc import ABC, abstractmethod


class IMcpServerReleaseClient(ABC):
    """同梱する MCP サーバーの公式リリース。取得したファイルはすべて検証してから返す。"""

    @abstractmethod
    def fetch_archive(self, version: str, archive_name: str) -> dict[str, bytes]:
        """リリースに添付されたアーカイブを取得し、検証して展開する。

        Args:
            version: リリースのタグ（例: v1.2.3）。
            archive_name: アーカイブのファイル名。

        Returns:
            {ファイル名: 中身}。ディレクトリ階層は捨てる。
        """

    @abstractmethod
    def fetch_third_party_licenses(self, version: str) -> dict[str, bytes]:
        """同梱ライブラリのライセンス一式を取得する。

        Args:
            version: リリースのタグ（例: v1.2.3）。

        Returns:
            {リポジトリ内のパス: 中身}。
        """
