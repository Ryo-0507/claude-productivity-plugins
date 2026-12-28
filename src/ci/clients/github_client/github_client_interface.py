"""GitHub のリポジトリとやり取りするインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path


class GithubClientInterface(ABC):
    """GitHub のリポジトリ 1 つとのやり取り。GitHub へのアクセスはすべてここを通す。"""

    @abstractmethod
    def new_release_tag(self) -> str:
        """新しいリリースのタグを作る。

        Returns:
            タグ。
        """

    @abstractmethod
    def release_asset_url(self, tag: str, asset_name: str) -> str:
        """リリースの添付ファイルのダウンロード URL を返す。

        Args:
            tag: リリースのタグ。
            asset_name: 添付ファイル名。

        Returns:
            ダウンロード URL。
        """

    @abstractmethod
    def release_exists(self, tag: str) -> bool:
        """リリースが公開済みかどうかを返す。

        Args:
            tag: リリースのタグ。

        Returns:
            公開済みなら True。
        """

    @abstractmethod
    def create_release(self, tag: str, target: str, asset_paths: list[Path]) -> None:
        """リリースを作成し、ファイルを添付する。

        Args:
            tag: リリースのタグ。
            target: タグを付けるコミット。
            asset_paths: 添付するファイル。
        """

    @abstractmethod
    def download_release_asset(self, tag: str, asset_name: str) -> bytes:
        """リリースの添付ファイルをダウンロードする。

        Args:
            tag: リリースのタグ。
            asset_name: 添付ファイル名。

        Returns:
            ファイルの中身。
        """

    @abstractmethod
    def verify_release_asset_attestation(self, tag: str, asset_name: str, asset: bytes, workflow: str) -> None:
        """リリースの添付ファイルが、指定したワークフローでそのタグからビルドされたことを、ビルド来歴の証明で検証する。

        Args:
            tag: リリースのタグ。
            asset_name: 添付ファイル名。
            asset: 添付ファイルの中身。
            workflow: ビルドしたワークフローの、リポジトリ内のパス。
        """

    @abstractmethod
    def download_files(self, tag: str, patterns: list[str], destination: Path) -> None:
        """リポジトリのファイルを、ディレクトリ構成を保ってダウンロードする。実行権限は引き継がない。

        Args:
            tag: 取得するタグ。
            patterns: 取得するファイル。git sparse-checkout のパターンで書く。
            destination: 出力先ディレクトリ。
        """
