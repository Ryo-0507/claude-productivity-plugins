"""plugins.toml のファイルを検証し、各プラグインの bootstrap/assets.txt（URL と sha256 の一覧）を作り直す。"""

import hashlib
import json
import subprocess
import tempfile
import tomllib
import urllib.request
from pathlib import Path

NPM_PROVENANCE_TYPE = "https://slsa.dev/provenance/v1"
REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGINS_TOML = REPO_ROOT / "src" / "ci" / "plugins.toml"


def download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def npm_attestation_bundle(url: str) -> bytes:
    """npm に登録された、ビルド来歴の証明を返す。"""
    attestations = json.loads(download(url))["attestations"]
    bundles = [attestation["bundle"] for attestation in attestations
               if attestation["predicateType"] == NPM_PROVENANCE_TYPE]
    if not bundles:
        raise SystemExit(f"ビルド来歴の証明がありません: {url}")
    return json.dumps(bundles[0]).encode()


def verify_attestation(archive_name: str, archive: bytes, release: dict) -> None:
    """公式のワークフローが、そのバージョンのタグからビルドしたことを確かめる。"""
    repository = release["repository"]
    with tempfile.TemporaryDirectory() as work_dir:
        path = Path(work_dir) / archive_name
        path.write_bytes(archive)
        command = ["gh", "attestation", "verify", str(path), "--repo", repository,
                   "--signer-workflow", f"{repository}/{release['release_workflow']}",
                   "--source-ref", f"refs/tags/{release['version']}"]
        if "npm_attestations_url" in release:
            bundle_path = Path(work_dir) / "bundle.json"
            bundle_path.write_bytes(npm_attestation_bundle(release["npm_attestations_url"]))
            command += ["--bundle", str(bundle_path), "--digest-alg", "sha512"]
        subprocess.run(command, check=True)


def expand_version(value: object, version: str) -> object:
    """設定の文字列に含まれる {version} と {version_number} を、バージョンに置き換える。"""
    if isinstance(value, dict):
        return {key: expand_version(item, version) for key, item in value.items()}
    return value.format(version=version, version_number=version.removeprefix("v"))


def verified_asset_lines(settings: dict) -> list[str]:
    """リリースのファイルをすべて検証し、assets.txt の行を返す。1 つでも検証に失敗したら終了する。"""
    release = expand_version(settings, settings["version"])
    if not release.keys() & {"checksums", "release_workflow"}:
        raise SystemExit(f"検証の方法が設定されていません: {release['download_url']}")
    if "checksums" in release:
        checksums = [line.split() for line in download(f"{release['download_url']}/{release['checksums']}")
                     .decode().splitlines()]

    lines = []
    for name, asset in release["assets"].items():
        archive_name = asset["archive"]
        url = f"{release['download_url']}/{archive_name}"
        archive = download(url)
        sha256 = hashlib.sha256(archive).hexdigest()
        if "checksums" in release and [sha256, archive_name] not in checksums:
            raise SystemExit(f"{archive_name} のチェックサムが公式の値と一致しません（取得値: {sha256}）")
        if "release_workflow" in release:
            verify_attestation(archive_name, archive, release)
        print(f"{archive_name}: 検証しました")
        lines.append(f"{name} {url} {sha256} {asset['executable']}")
    return lines


def main() -> None:
    plugins = tomllib.loads(PLUGINS_TOML.read_text(encoding="utf-8"))
    for plugin_name, releases in plugins.items():
        lines = [line for release in releases for line in verified_asset_lines(release)]
        assets_path = REPO_ROOT / "plugins" / plugin_name / "bootstrap" / "assets.txt"
        assets_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
