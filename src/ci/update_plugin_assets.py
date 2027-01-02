"""plugins.toml のファイルを検証し、各プラグインの bootstrap/assets.txt（URL と sha256 の一覧）を作り直す。"""

import hashlib
import subprocess
import tempfile
import tomllib
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGINS_TOML = REPO_ROOT / "src" / "ci" / "plugins.toml"


def download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def verify_attestation(archive_name: str, archive: bytes, release: dict) -> None:
    """公式のワークフローが、そのバージョンのタグからビルドしたことを確かめる。"""
    repository = release["repository"]
    with tempfile.TemporaryDirectory() as work_dir:
        path = Path(work_dir) / archive_name
        path.write_bytes(archive)
        subprocess.run(["gh", "attestation", "verify", str(path), "--repo", repository,
                        "--signer-workflow", f"{repository}/{release['release_workflow']}",
                        "--source-ref", f"refs/tags/{release['version']}"], check=True)


def verified_asset_lines(release: dict) -> list[str]:
    """リリースのファイルをすべて検証し、assets.txt の行を返す。1 つでも検証に失敗したら終了する。"""
    version = release["version"]
    release_url = f"https://github.com/{release['repository']}/releases/download/{version}"
    checksums_name = release["checksums"].format(version_number=version.removeprefix("v"))
    checksums = [line.split() for line in download(f"{release_url}/{checksums_name}").decode().splitlines()]

    lines = []
    for platform, asset in release["assets"].items():
        archive_name = asset["archive"]
        url = f"{release_url}/{archive_name}"
        archive = download(url)
        sha256 = hashlib.sha256(archive).hexdigest()
        if [sha256, archive_name] not in checksums:
            raise SystemExit(f"{archive_name} のチェックサムが公式の値と一致しません（取得値: {sha256}）")
        verify_attestation(archive_name, archive, release)
        print(f"{archive_name}: 検証しました")
        lines.append(f"{platform} {url} {sha256} {asset['executable']}")
    return lines


def main() -> None:
    plugins = tomllib.loads(PLUGINS_TOML.read_text(encoding="utf-8"))
    for plugin_name, releases in plugins.items():
        lines = [line for release in releases for line in verified_asset_lines(release)]
        assets_path = REPO_ROOT / "plugins" / plugin_name / "bootstrap" / "assets.txt"
        assets_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
