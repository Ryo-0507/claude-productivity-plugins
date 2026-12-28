"""github-mcp-server の公式リリースの代わりになるテストデータ。"""

import hashlib
import io
import sys
import tarfile
import zipfile
from pathlib import Path

from fakes.fake_github_client import FakeGithubClient

VERSION = "v1.0.0"
LICENSE_PATHS = ["/third-party/"]
CHECKSUMS_NAME = "github-mcp-server_1.0.0_checksums.txt"
LINUX_ARCHIVE_NAME = "github-mcp-server_Linux_x86_64.tar.gz"
MAC_ARM_EXECUTABLE = b"mac arm64 executable"
MAC_INTEL_EXECUTABLE = b"mac x86_64 executable"
WINDOWS_EXECUTABLE = b"windows executable"


def tool(name: str, annotations: dict | None) -> dict:
    """MCP サーバーが返すツールを作る。

    Args:
        name: ツール名。
        annotations: ツールの注釈。None なら付けない。

    Returns:
        ツール。
    """
    return {"name": name, "inputSchema": {"type": "object"}, **({"annotations": annotations} if annotations else {})}


READ_TOOL = tool("read_tool", {"readOnlyHint": True})
WRITE_TOOL = tool("write_tool", {"readOnlyHint": False})
UNKNOWN_TOOL = tool("unknown_tool", None)


def upstream_with_tools(*tool_pages: list[dict]) -> FakeGithubClient:
    """指定したツールを提供する github-mcp-server を公開しているリポジトリを作る。

    Args:
        tool_pages: MCP サーバーが 1 ページごとに返すツール。

    Returns:
        上流のリポジトリ。
    """
    server_code = Path(__file__).with_name("fake_mcp_server.py").read_text(encoding="utf-8")
    server_code = server_code.replace("TOOL_PAGES: list[list[dict]]", f"TOOL_PAGES = {tool_pages!r}")
    archives = {
        LINUX_ARCHIVE_NAME: _tar_gz("github-mcp-server", f"#!{sys.executable}\n{server_code}".encode()),
        "github-mcp-server_Darwin_arm64.tar.gz": _tar_gz("github-mcp-server", MAC_ARM_EXECUTABLE),
        "github-mcp-server_Darwin_x86_64.tar.gz": _tar_gz("github-mcp-server", MAC_INTEL_EXECUTABLE),
        "github-mcp-server_Windows_x86_64.zip": _zip("github-mcp-server.exe", WINDOWS_EXECUTABLE),
    }
    checksums = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in archives.items())

    upstream = FakeGithubClient()
    upstream.assets = {**archives, CHECKSUMS_NAME: checksums.encode()}
    upstream.files = {"third-party/library/LICENSE": "library license", "README.md": "readme"}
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
