"""nodejs.org と通信しない NodeClientInterface。"""

from clients.node_client.node_client_interface import NodeClientInterface


class FakeNodeClient(NodeClientInterface):
    """チェックサムをメモリに持つ公式サイト。"""

    def __init__(self) -> None:
        """配布物のない公式サイトを作る。"""
        # バージョンごとに {ファイル名: sha256} を持つ
        self.checksums: dict[str, dict[str, str]] = {}

    def archive_url(self, version: str, archive_name: str) -> str:
        return f"https://node.example/{version}/{archive_name}"

    def fetch_checksums(self, version: str) -> dict[str, str]:
        return self.checksums[version]
