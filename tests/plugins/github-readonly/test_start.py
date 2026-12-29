import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins" / "github-readonly"
SERVER_ARGS = json.loads((PLUGIN_ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["github"]["args"]
GITHUB_TOKEN_ENV_VARS = ("GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN")
UNREACHABLE_URL = "http://127.0.0.1:9/archive"


def start_command(plugin_root: Path) -> list[str]:
    return [str(plugin_root / "bootstrap" / ("start.cmd" if os.name == "nt" else "start")), *SERVER_ARGS]


def plugin_env(data_dir: Path) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items() if name not in GITHUB_TOKEN_ENV_VARS}
    return {**env, "CLAUDE_PLUGIN_DATA": str(data_dir)}


def list_tools(data_dir: Path, plugin_root: Path = PLUGIN_ROOT) -> list[dict]:
    with subprocess.Popen(start_command(plugin_root), env=plugin_env(data_dir), encoding="utf-8",
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        def send(message: dict) -> None:
            server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            server.stdin.flush()

        def request(method: str, params: dict) -> dict:
            send({"id": method, "method": method, "params": params})
            for line in server.stdout:
                message = json.loads(line)
                if message.get("id") == method:
                    return message["result"]
            raise RuntimeError(f"{method} に応答せずに終了しました")

        request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "test", "version": "0"}})
        send({"method": "notifications/initialized"})
        page = request("tools/list", {})
        tools = page["tools"]
        while cursor := page.get("nextCursor"):
            page = request("tools/list", {"cursor": cursor})
            tools += page["tools"]
        return tools


def copy_plugin(destination: Path, pattern: str, replacement: str) -> Path:
    """assets.txt の、正規表現に一致する部分を書き換えたプラグインを作る。"""
    shutil.copytree(PLUGIN_ROOT, destination)
    assets_path = destination / "bootstrap" / "assets.txt"
    assets_path.write_text(re.sub(pattern, replacement, assets_path.read_text(encoding="utf-8"), flags=re.MULTILINE),
                           encoding="utf-8")
    return destination


def start_and_fail(plugin_root: Path, data_dir: Path) -> str:
    """起動に失敗することを確かめ、標準エラー出力を返す。"""
    result = subprocess.run(start_command(plugin_root), env=plugin_env(data_dir), encoding="utf-8", errors="replace",
                            stdin=subprocess.DEVNULL, capture_output=True)
    assert result.returncode != 0
    assert result.stdout == ""
    return result.stderr


@pytest.fixture(scope="module")
def installed_data_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    data_dir = tmp_path_factory.mktemp("取得済み") / "plugin data"
    list_tools(data_dir)
    return data_dir


class Test起動:
    def test_使えるツールは_すべて読み取り専用である(self, installed_data_dir: Path):
        tools = list_tools(installed_data_dir)

        assert tools
        assert [tool["name"] for tool in tools if not tool.get("annotations", {}).get("readOnlyHint")] == []

    def test_2回目からは_取得せずに起動する(self, tmp_path: Path, installed_data_dir: Path):
        plugin_root = copy_plugin(tmp_path / "plugin", r"https://\S+", UNREACHABLE_URL)

        assert list_tools(installed_data_dir, plugin_root)

    def test_同時に起動しても_どちらも使えて途中のファイルを残さない(self, tmp_path: Path):
        data_dir = tmp_path / "plugin data"

        with ThreadPoolExecutor() as executor:
            first, second = executor.map(list_tools, [data_dir, data_dir])

        assert first
        assert first == second
        assert len(list(data_dir.iterdir())) == 1


class Test起動の失敗:
    def test_ハッシュが最後の1文字だけ違っても_起動せずファイルを残さない(self, tmp_path: Path):
        plugin_root = copy_plugin(tmp_path / "tampered plugin", r"\b([0-9a-f]{63})[0-9a-f]\b", r"\1x")
        data_dir = tmp_path / "plugin data"

        assert re.search("ハッシュが一致しません|Hash mismatch", start_and_fail(plugin_root, data_dir))
        assert list(data_dir.iterdir()) == []

    def test_取得できなければ_起動せずファイルを残さない(self, tmp_path: Path):
        plugin_root = copy_plugin(tmp_path / "plugin", r"https://\S+", UNREACHABLE_URL)
        data_dir = tmp_path / "plugin data"

        start_and_fail(plugin_root, data_dir)

        assert list(data_dir.iterdir()) == []

    def test_名前の前半だけが同じ環境しかなければ_対応していないと伝える(self, tmp_path: Path):
        plugin_root = copy_plugin(tmp_path / "plugin", r"^(\S+) ", r"\1-other ")
        data_dir = tmp_path / "plugin data"

        assert re.search("対応していない環境です|Unsupported platform", start_and_fail(plugin_root, data_dir))
        assert not data_dir.exists()
