import hashlib
import io
import json
import subprocess
import urllib.error
from pathlib import Path

import pytest

import update_plugin_assets

RELEASE_URL = "https://github.com/example/server/releases/download/v1.2.3"
OLD_ASSETS = "更新前の一覧\n"
NPM_URL = "https://npm.example"
NPM_ATTESTATION = f"""
    repository = "example/server"
    release_workflow = ".github/workflows/release.yml"
    npm_attestations_url = "{NPM_URL}/attestations/server@{{version}}"
"""
NPM_PUBLISH_TYPE = "https://github.com/npm/attestation/tree/main/specs/publish/v0.1"
NPM_PROVENANCE_TYPE = "https://slsa.dev/provenance/v1"


def sha256_of(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def checksums_of(files: dict[str, bytes]) -> bytes:
    return "".join(f"{sha256_of(content)}  {name}\n" for name, content in files.items()).encode()


class FakeRepository:
    """一時ディレクトリに置いたこのリポジトリと、取得元のリリース。"""

    def __init__(self, root: Path):
        self.root = root
        self.archives = {"server_mac.tar.gz": b"mac", "server_windows.zip": b"windows"}
        self.release_files = {f"{RELEASE_URL}/{name}": content for name, content in self.archives.items()}
        self.set_checksums(checksums_of(self.archives))
        self.attestation_commands: list[list[str]] = []
        self.unattested_archive: str | None = None
        (root / "src" / "ci").mkdir(parents=True)

    def set_checksums(self, content: bytes) -> None:
        self.release_files[f"{RELEASE_URL}/server_1.2.3_checksums.txt"] = content

    def define_plugins(self, *names: str) -> None:
        self.plugins_toml.write_text("".join(f"""
            [[{name}]]
            repository = "example/server"
            version = "v1.2.3"
            download_url = "https://github.com/example/server/releases/download/{{version}}"
            release_workflow = ".github/workflows/release.yml"
            checksums = "server_{{version_number}}_checksums.txt"
            [{name}.assets]
            Darwin-arm64 = {{ archive = "server_mac.tar.gz", executable = "server" }}
            Windows-AMD64 = {{ archive = "server_windows.zip", executable = "server.exe" }}
        """ for name in names), encoding="utf-8")
        for name in names:
            self.assets_path(name).parent.mkdir(parents=True)
            self.assets_path(name).write_text(OLD_ASSETS, encoding="utf-8")

    def define_npm_plugin(self, verification: str) -> None:
        self.archives = {"server-1.2.3.tgz": b"npm"}
        self.release_files[f"{NPM_URL}/server-1.2.3.tgz"] = b"npm"
        self.plugins_toml.write_text(f"""
            [[a]]
            version = "1.2.3"
            download_url = "{NPM_URL}"
            {verification}
            [a.assets]
            server = {{ archive = "server-{{version}}.tgz", executable = "package-{{version}}/index.js" }}
        """, encoding="utf-8")
        self.assets_path("a").parent.mkdir(parents=True)
        self.assets_path("a").write_text(OLD_ASSETS, encoding="utf-8")

    def set_npm_attestations(self, *predicate_types: str) -> None:
        self.release_files[f"{NPM_URL}/attestations/server@1.2.3"] = json.dumps({"attestations": [
            {"predicateType": predicate_type, "bundle": {"type": predicate_type}} for predicate_type in predicate_types
        ]}).encode()

    @property
    def plugins_toml(self) -> Path:
        return self.root / "src" / "ci" / "plugins.toml"

    def assets_path(self, plugin_name: str) -> Path:
        return self.root / "plugins" / plugin_name / "bootstrap" / "assets.txt"

    def assets(self, plugin_name: str) -> str:
        return self.assets_path(plugin_name).read_text(encoding="utf-8")

    def urlopen(self, url: str, timeout: int) -> io.BytesIO:
        if url not in self.release_files:
            raise urllib.error.URLError(f"{url} がありません")
        return io.BytesIO(self.release_files[url])

    def run(self, command: list[str], check: bool) -> None:
        archive = Path(command[3])
        assert archive.read_bytes() == self.archives[archive.name]
        if "--bundle" in command:
            self.npm_bundle = json.loads(Path(command[command.index("--bundle") + 1]).read_bytes())
            command = [Path(argument).name if argument.endswith("bundle.json") else argument for argument in command]
        self.attestation_commands.append([*command[:3], archive.name, *command[4:]])
        if archive.name == self.unattested_archive:
            raise subprocess.CalledProcessError(1, command)


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeRepository:
    fake = FakeRepository(tmp_path)
    monkeypatch.setattr(update_plugin_assets, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(update_plugin_assets, "PLUGINS_TOML", fake.plugins_toml)
    monkeypatch.setattr("urllib.request.urlopen", fake.urlopen)
    monkeypatch.setattr("subprocess.run", fake.run)
    return fake


EXPECTED_ASSETS = (
    f"Darwin-arm64 {RELEASE_URL}/server_mac.tar.gz {sha256_of(b'mac')} server\n"
    f"Windows-AMD64 {RELEASE_URL}/server_windows.zip {sha256_of(b'windows')} server.exe\n"
)


class Test一覧の更新:
    def test_環境ごとに_URLとsha256と実行ファイル名を書く(self, repository: FakeRepository):
        repository.define_plugins("a")

        update_plugin_assets.main()

        assert repository.assets("a") == EXPECTED_ASSETS

    def test_プラグインが複数あれば_それぞれの一覧を更新する(self, repository: FakeRepository):
        repository.define_plugins("a", "b")

        update_plugin_assets.main()

        assert [repository.assets("a"), repository.assets("b")] == [EXPECTED_ASSETS, EXPECTED_ASSETS]

    def test_すべてのファイルについて_公式のワークフローがそのタグからビルドしたことを確かめる(self, repository: FakeRepository):
        repository.define_plugins("a")

        update_plugin_assets.main()

        assert repository.attestation_commands == [
            ["gh", "attestation", "verify", name, "--repo", "example/server",
             "--signer-workflow", "example/server/.github/workflows/release.yml", "--source-ref", "refs/tags/v1.2.3"]
            for name in ("server_mac.tar.gz", "server_windows.zip")
        ]

    def test_npmのファイルは_npmに登録されたビルド来歴の証明で確かめる(self, repository: FakeRepository):
        repository.define_npm_plugin(NPM_ATTESTATION)
        repository.set_npm_attestations(NPM_PUBLISH_TYPE, NPM_PROVENANCE_TYPE)

        update_plugin_assets.main()

        assert repository.npm_bundle == {"type": NPM_PROVENANCE_TYPE}
        assert repository.attestation_commands == [
            ["gh", "attestation", "verify", "server-1.2.3.tgz", "--repo", "example/server",
             "--signer-workflow", "example/server/.github/workflows/release.yml", "--source-ref", "refs/tags/1.2.3",
             "--bundle", "bundle.json", "--digest-alg", "sha512"],
        ]
        assert repository.assets("a") == (
            f"server {NPM_URL}/server-1.2.3.tgz {sha256_of(b'npm')} package-1.2.3/index.js\n")

    def test_ビルド来歴の設定がなければ_チェックサムだけで確かめる(self, repository: FakeRepository):
        repository.define_npm_plugin('checksums = "checksums.txt"')
        repository.release_files[f"{NPM_URL}/checksums.txt"] = checksums_of(repository.archives)

        update_plugin_assets.main()

        assert repository.attestation_commands == []
        assert repository.assets("a") != OLD_ASSETS


class Test検証の失敗:
    """どの失敗でも、途中まで検証できた分を含めて一覧を書き換えない。"""

    def test_最後のファイルのチェックサムが1文字だけ違えば_止まる(self, repository: FakeRepository):
        repository.define_plugins("a")
        correct = sha256_of(b"windows")
        wrong = correct[:-1] + ("0" if correct[-1] != "0" else "1")
        repository.set_checksums(checksums_of(repository.archives).replace(correct.encode(), wrong.encode()))

        with pytest.raises(SystemExit, match="server_windows.zip のチェックサムが公式の値と一致しません"):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS

    def test_別のファイルのチェックサムとだけ一致しても_止まる(self, repository: FakeRepository):
        repository.define_plugins("a")
        repository.set_checksums(checksums_of({"other.tar.gz": b"mac", "server_windows.zip": b"windows"}))

        with pytest.raises(SystemExit, match="server_mac.tar.gz のチェックサムが公式の値と一致しません"):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS

    def test_チェックサムの一覧が空なら_止まる(self, repository: FakeRepository):
        repository.define_plugins("a")
        repository.set_checksums(b"")

        with pytest.raises(SystemExit, match="server_mac.tar.gz のチェックサムが公式の値と一致しません"):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS

    def test_最後のファイルのビルド来歴を確かめられなければ_止まる(self, repository: FakeRepository):
        repository.define_plugins("a")
        repository.unattested_archive = "server_windows.zip"

        with pytest.raises(subprocess.CalledProcessError):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS

    def test_ファイルを取得できなければ_止まる(self, repository: FakeRepository):
        repository.define_plugins("a")
        del repository.release_files[f"{RELEASE_URL}/server_windows.zip"]

        with pytest.raises(urllib.error.URLError):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS

    @pytest.mark.parametrize("predicate_types", [[], [NPM_PUBLISH_TYPE]])
    def test_npmにビルド来歴の証明がなければ_止まる(self, repository: FakeRepository, predicate_types: list[str]):
        repository.define_npm_plugin(NPM_ATTESTATION)
        repository.set_npm_attestations(*predicate_types)

        with pytest.raises(SystemExit, match="ビルド来歴の証明がありません"):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS

    def test_検証の方法が1つも設定されていなければ_止まる(self, repository: FakeRepository):
        repository.define_npm_plugin("")

        with pytest.raises(SystemExit, match="検証の方法が設定されていません"):
            update_plugin_assets.main()

        assert repository.assets("a") == OLD_ASSETS
