import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins" / "chatwork"
SWITCHES = json.loads((PLUGIN_ROOT / "tools.json").read_text(encoding="utf-8"))
ALWAYS_ON = SWITCHES.pop("always_on")
DEFAULT_SWITCHES = ["allow_post", "allow_task", "allow_read_status"]
SETTINGS_ALL_OFF = {f"PLUGIN_SETTING_{switch.upper()}": "false" for switch in SWITCHES}
ONE_DAY = 24 * 60 * 60


def start_command(plugin_root: Path) -> list[str]:
    return [str(plugin_root / "bootstrap" / ("start.cmd" if os.name == "nt" else "start")),
            str(plugin_root / "launcher.mjs")]


def plugin_env(data_dir: Path, settings: dict[str, str]) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items()
           if not name.startswith("CHATWORK_") and name != "CLAUDE_CODE_REMOTE"}
    return {**env, "NODE_USE_ENV_PROXY": "1", "CLAUDE_PLUGIN_DATA": str(data_dir), **settings}


def request(command: list[str], env: dict[str, str], method: str, params: dict) -> dict:
    """MCP サーバーを起動し、1 つだけリクエストを送って、応答を返す。"""
    messages = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                     "clientInfo": {"name": "test", "version": "0"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": method, "params": params},
    ]
    with subprocess.Popen(command, env=env, encoding="utf-8",
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        for message in messages:
            server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            server.stdin.flush()
        for line in server.stdout:
            response = json.loads(line)
            if response.get("id") == 2:
                return response
    raise RuntimeError(f"{method} に応答せずに終了しました")


def tool_names(response: dict) -> list[str]:
    return sorted(tool["name"] for tool in response["result"]["tools"])


def list_tools(data_dir: Path, settings: dict[str, str] | None = None) -> list[str]:
    return tool_names(request(start_command(PLUGIN_ROOT), plugin_env(data_dir, settings or {}), "tools/list", {}))


def call_tool(data_dir: Path, name: str, settings: dict[str, str] | None = None) -> dict:
    return request(start_command(PLUGIN_ROOT), plugin_env(data_dir, settings or {}), "tools/call",
                   {"name": name, "arguments": {}})


def tools_with(*switches: str) -> list[str]:
    return sorted([*ALWAYS_ON, *(tool for switch in switches for tool in SWITCHES[switch])])


@pytest.fixture(scope="module")
def installed_data_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    data_dir = tmp_path_factory.mktemp("取得済み") / "plugin data"
    list_tools(data_dir)
    return data_dir


class Test取得:
    def test_同時に起動しても_どちらも使えて途中のファイルを残さない(self, tmp_path: Path):
        data_dir = tmp_path / "plugin data"

        with ThreadPoolExecutor() as executor:
            first, second = executor.map(list_tools, [data_dir, data_dir])

        assert first == second == tools_with(*DEFAULT_SWITCHES)
        assert len(list(data_dir.iterdir())) == 2

    def test_MCPサーバーのハッシュが最後の1文字だけ違っても_起動せずファイルを残さない(
            self, tmp_path: Path, installed_data_dir: Path):
        plugin_root = tmp_path / "tampered plugin"
        shutil.copytree(PLUGIN_ROOT, plugin_root)
        assets_path = plugin_root / "bootstrap" / "assets.txt"
        assets_path.write_text(re.sub(r"^(chatwork-mcp-server \S+ [0-9a-f]{63})[0-9a-f]", r"\1x",
                                      assets_path.read_text(encoding="utf-8"), flags=re.MULTILINE), encoding="utf-8")
        data_dir = tmp_path / "plugin data"
        shutil.copytree(installed_data_dir, data_dir)
        before = sorted(data_dir.iterdir())

        result = subprocess.run(start_command(plugin_root), env=plugin_env(data_dir, {}), encoding="utf-8",
                                errors="replace", stdin=subprocess.DEVNULL, capture_output=True)

        assert result.returncode != 0
        assert "ハッシュが一致しません" in result.stderr
        assert sorted(data_dir.iterdir()) == before

    def test_1日より古いファイルだけを消し_今使うファイルは古くても残す(self, installed_data_dir: Path):
        current = sorted(installed_data_dir.iterdir())
        for path in current:
            os.utime(path, (0, 0))
        old = installed_data_dir / "old"
        recent = installed_data_dir / "download-recent"
        for path, age in [(old, ONE_DAY + 60), (recent, ONE_DAY - 60)]:
            path.mkdir()
            os.utime(path, (time.time() - age,) * 2)

        list_tools(installed_data_dir)

        assert sorted(installed_data_dir.iterdir()) == sorted([*current, recent])


class Testツールのスイッチ:
    def test_上流のすべてのツールが_常に使えるかスイッチのどれか1つに分類されている(self, installed_data_dir: Path):
        [server] = installed_data_dir.glob("*.mjs")
        [node] = [path for path in installed_data_dir.iterdir() if path.is_file() and path != server]

        response = request([str(node), str(server)], plugin_env(installed_data_dir, {}), "tools/list", {})

        assert tool_names(response) == tools_with(*SWITCHES)

    @pytest.mark.parametrize("settings", [{}, {"PLUGIN_SETTING_ALLOW_POST": "", "CHATWORK_ALLOW_DELETE": ""}])
    def test_設定がないか空なら_初期値を使う(self, installed_data_dir: Path, settings: dict[str, str]):
        assert list_tools(installed_data_dir, settings) == tools_with(*DEFAULT_SWITCHES)

    @pytest.mark.parametrize("switch", SWITCHES)
    @pytest.mark.parametrize("prefix", ["PLUGIN_SETTING", "CHATWORK"])
    def test_プラグインの設定でも環境変数でも_1つだけオンにできる(
            self, installed_data_dir: Path, prefix: str, switch: str):
        settings = {**SETTINGS_ALL_OFF, f"{prefix}_{switch.upper()}": "true"}

        assert list_tools(installed_data_dir, settings) == tools_with(switch)

    def test_環境変数は_プラグインの設定より優先する(self, installed_data_dir: Path):
        settings = {"PLUGIN_SETTING_ALLOW_POST": "true", "CHATWORK_ALLOW_POST": "false"}

        assert list_tools(installed_data_dir, settings) == tools_with("allow_task", "allow_read_status")

    def test_オフのツールは_呼び出しも拒否する(self, installed_data_dir: Path):
        response = call_tool(installed_data_dir, "delete_room_message")

        assert "オフになっています" in response["error"]["message"]


class Testトークン:
    MISSING_TOKEN_MESSAGE = "CHATWORK_API_TOKEN is not set"

    def test_PCで設定していなければ_その旨を返す(self, installed_data_dir: Path):
        response = call_tool(installed_data_dir, "get_me")

        assert self.MISSING_TOKEN_MESSAGE in response["result"]["content"][0]["text"]

    def test_クラウドでは_設定していなくてもChatworkに接続する(self, installed_data_dir: Path):
        response = call_tool(installed_data_dir, "get_me", {"CLAUDE_CODE_REMOTE": "true"})

        assert self.MISSING_TOKEN_MESSAGE not in response["result"]["content"][0]["text"]
