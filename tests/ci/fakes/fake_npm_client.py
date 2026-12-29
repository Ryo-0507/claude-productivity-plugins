"""npm と通信しない NpmClientInterface。"""

from clients.npm_client.npm_client_interface import NpmClientInterface


class FakeNpmClient(NpmClientInterface):
    """アーカイブをメモリに持つパッケージ。テストは属性を書き換えて状態を作る。"""

    def __init__(self) -> None:
        """アーカイブのないパッケージを作る。"""
        # バージョンごとのアーカイブの中身
        self.archives: dict[str, bytes] = {}
        self.attested_workflow = ""

    def archive_url(self, version: str) -> str:
        return f"https://npm.example/{version}.tgz"

    def download_archive(self, version: str) -> bytes:
        return self.archives[version]

    def verify_provenance(self, version: str, archive: bytes, workflow: str) -> None:
        if archive != self.archives[version] or workflow != self.attested_workflow:
            raise RuntimeError(f"{version} のビルド来歴を検証できません")
