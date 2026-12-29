"""npm のパッケージを取得するインターフェース。"""

from abc import ABC, abstractmethod


class NpmClientInterface(ABC):
    """npm のパッケージ 1 つとのやり取り。npm へのアクセスはすべてここを通す。"""

    @abstractmethod
    def archive_url(self, version: str) -> str:
        """パッケージのアーカイブのダウンロード URL を返す。

        Args:
            version: パッケージのバージョン。

        Returns:
            ダウンロード URL。
        """

    @abstractmethod
    def download_archive(self, version: str) -> bytes:
        """パッケージのアーカイブをダウンロードする。

        Args:
            version: パッケージのバージョン。

        Returns:
            アーカイブの中身。
        """

    @abstractmethod
    def verify_provenance(self, version: str, archive: bytes, workflow: str) -> None:
        """アーカイブが、指定したワークフローでそのバージョンのタグからビルドされたことを、ビルド来歴の証明で検証する。

        Args:
            version: パッケージのバージョン。同じ名前のタグからビルドされていることを確かめる。
            archive: アーカイブの中身。
            workflow: ビルドしたワークフローの、リポジトリ内のパス。
        """
