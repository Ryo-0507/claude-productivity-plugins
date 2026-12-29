"""HTTPS と gh コマンドで npm のパッケージを取得・検証する。"""

import json
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

from clients.npm_client.npm_client_interface import NpmClientInterface

REGISTRY_URL = "https://registry.npmjs.org"
PROVENANCE_PREDICATE_TYPE = "https://slsa.dev/provenance/v1"


class NpmClient(NpmClientInterface):
    """HTTPS と gh コマンドで npm のパッケージを取得・検証する。"""

    def __init__(self, package: str, repository: str):
        """パッケージと、そのビルド元を指定する。

        Args:
            package: npm のパッケージ名。
            repository: ビルド元の、owner/repo 形式のリポジトリ名。
        """
        self._package = package
        self._repository = repository

    def archive_url(self, version: str) -> str:
        return f"{REGISTRY_URL}/{self._package}/-/{self._package.split('/')[-1]}-{version}.tgz"

    def download_archive(self, version: str) -> bytes:
        return self._get(self.archive_url(version))

    def verify_provenance(self, version: str, archive: bytes, workflow: str) -> None:
        signer_workflow = f"{self._repository}/{workflow}"
        source_ref = f"refs/tags/{version}"
        with tempfile.TemporaryDirectory() as tmp:
            archive_path = Path(tmp) / "package.tgz"
            archive_path.write_bytes(archive)
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(self._fetch_provenance_bundle(version)), encoding="utf-8")
            subprocess.run(["gh", "attestation", "verify", str(archive_path), "--repo", self._repository,
                            "--bundle", str(bundle_path), "--digest-alg", "sha512",
                            "--signer-workflow", signer_workflow, "--source-ref", source_ref, "--format", "json"],
                           check=True, stdout=subprocess.DEVNULL)
        print(f"{self._package} {version}: ビルド来歴の証明を確認しました（{signer_workflow}, {source_ref}）")

    def _fetch_provenance_bundle(self, version: str) -> dict:
        """npm に登録されたビルド来歴の証明を取得する。なければ終了する。

        Args:
            version: パッケージのバージョン。

        Returns:
            Sigstore 形式の証明。
        """
        package = urllib.parse.quote(self._package, safe="@")
        response = json.loads(self._get(f"{REGISTRY_URL}/-/npm/v1/attestations/{package}@{version}"))
        for attestation in response["attestations"]:
            if attestation["predicateType"] == PROVENANCE_PREDICATE_TYPE:
                return attestation["bundle"]
        raise SystemExit(f"{self._package} {version} にビルド来歴の証明がありません")

    @staticmethod
    def _get(url: str) -> bytes:
        """URL の中身を取得する。

        Args:
            url: 取得する URL。

        Returns:
            中身。
        """
        with urllib.request.urlopen(url, timeout=120) as res:
            return res.read()
