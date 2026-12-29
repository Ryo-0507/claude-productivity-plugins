"""github-mcp-server の公式リリースの代わりになるテストデータ。"""

import hashlib
import io
import sys
import tarfile
import zipfile
from collections.abc import Sequence
from pathlib import Path

from fakes.fake_github_client import FakeGithubClient

VERSION = "v1.0.0"
LICENSE_PATHS = ["/third-party/"]
CHECKSUMS_NAME = "github-mcp-server_1.0.0_checksums.txt"
LINUX_ARCHIVE_NAME = "github-mcp-server_Linux_x86_64.tar.gz"
WINDOWS_ARCHIVE_NAME = "github-mcp-server_Windows_x86_64.zip"
SERVER_ARGS = [
    "stdio", "--read-only", "--toolsets", "context,repos,issues,pull_requests", "--oauth-scopes", "repo,read:org",
    "--lockdown-mode",
]
EXECUTABLES = {
    "windows": b"windows executable",
    "mac_apple_silicon": b"mac arm64 executable",
    "mac_intel": b"mac x86_64 executable",
}
READ_TOOL = {"name": "read_tool", "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": True}}
WRITE_TOOL = {"name": "write_tool", "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": False}}
UNKNOWN_TOOL = {"name": "unknown_tool", "inputSchema": {"type": "object"}}


def create_upstream(tool_pages: Sequence[Sequence[dict]] = ((READ_TOOL,),)) -> FakeGithubClient:
    """github-mcp-server を公開しているリポジトリを作る。

    Args:
        tool_pages: MCP サーバーが 1 ページごとに返すツール。

    Returns:
        上流のリポジトリ。
    """
    server_code = Path(__file__).with_name("fake_mcp_server.py").read_text(encoding="utf-8")
    server = f"#!{sys.executable}\nEXPECTED_ARGS = {SERVER_ARGS!r}\nTOOL_PAGES = {tool_pages!r}\n{server_code}"
    archives = {
        LINUX_ARCHIVE_NAME: _tar_gz("github-mcp-server", server.encode()),
        "github-mcp-server_Darwin_arm64.tar.gz": _tar_gz("github-mcp-server", EXECUTABLES["mac_apple_silicon"]),
        "github-mcp-server_Darwin_x86_64.tar.gz": _tar_gz("github-mcp-server", EXECUTABLES["mac_intel"]),
        WINDOWS_ARCHIVE_NAME: _zip("github-mcp-server.exe", EXECUTABLES["windows"]),
    }
    checksums = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in archives.items())

    upstream = FakeGithubClient()
    upstream.assets = {VERSION: {**archives, CHECKSUMS_NAME: checksums.encode()}}
    upstream.files = {VERSION: {"third-party/library/LICENSE": "library license", "README.md": "readme"}}
    upstream.attested_workflow = ".github/workflows/goreleaser.yml"
    return upstream


def _tar_gz(executable_name: str, executable: bytes) -> bytes:
    """実行ファイルとライセンスを、ディレクトリに入れた tar.gz を作る。

    Args:
        executable_name: 実行ファイル名。
        executable: 実行ファイルの中身。

    Returns:
        tar.gz の中身。
    """
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tf:
        directory = tarfile.TarInfo("release")
        directory.type = tarfile.DIRTYPE
        tf.addfile(directory)
        for name, data in {executable_name: executable, "LICENSE": b"upstream license"}.items():
            info = tarfile.TarInfo(f"release/{name}")
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _zip(executable_name: str, executable: bytes) -> bytes:
    """実行ファイルとライセンスを、ディレクトリに入れた zip を作る。

    Args:
        executable_name: 実行ファイル名。
        executable: 実行ファイルの中身。

    Returns:
        zip の中身。
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.mkdir("release")
        zf.writestr(f"release/{executable_name}", executable)
        zf.writestr("release/LICENSE", b"upstream license")
    return buffer.getvalue()
