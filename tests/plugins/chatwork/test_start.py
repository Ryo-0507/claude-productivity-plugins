import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins" / "chatwork"
MCP_SERVER = json.loads((PLUGIN_ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["chatwork"]
SWITCHES = json.loads((PLUGIN_ROOT / "tools.json").read_text(encoding="utf-8"))
ALWAYS_ON = SWITCHES.pop("always_on")


def start_command(plugin_root: Path) -> list[str]:
    args = [arg.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin_root)) for arg in MCP_SERVER["args"]]
    return [shutil.which(MCP_SERVER["command"]), *args]


def plugin_env(settings: dict[str, str]) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items()
           if not name.startswith("CHATWORK_") and name != "CLAUDE_CODE_REMOTE"}
    return {**env, **settings}


def copy_plugin(destination: Path) -> Path:
    """まだ何も取得していないプラグインを作る。"""
    return shutil.copytree(PLUGIN_ROOT, destination, ignore=shutil.ignore_patterns("node_modules"))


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


def list_tools(plugin_root: Path, settings: dict[str, str] | None = None) -> list[str]:
    return tool_names(request(start_command(plugin_root), plugin_env(settings or {}), "tools/list", {}))


def call_tool(plugin_root: Path, name: str, settings: dict[str, str] | None = None) -> dict:
    return request(start_command(plugin_root), plugin_env(settings or {}), "tools/call",
                   {"name": name, "arguments": {}})


def tools_with(*switches: str) -> list[str]:
    return sorted([*ALWAYS_ON, *(tool for switch in switches for tool in SWITCHES[switch])])


@pytest.fixture(scope="module")
def plugin_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    plugin_root = copy_plugin(tmp_path_factory.mktemp("取得済み") / "chatwork plugin")
    list_tools(plugin_root)
    return plugin_root


class Test取得:
    def test_初回の同時起動で取得が競合しても_次の起動では使える(self, tmp_path: Path):
        plugin_root = copy_plugin(tmp_path / "chatwork plugin")
        env = plugin_env({"BUN_INSTALL_CACHE_DIR": str(tmp_path / "cache")})

        starting = [subprocess.Popen(start_command(plugin_root), env=env, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL) for _ in range(2)]
        for server in starting:
            server.wait(timeout=120)

        assert list_tools(plugin_root, env) == tools_with()

    def test_2回目からは_取得せずに起動する(self, plugin_root: Path, tmp_path: Path):
        offline = {"BUN_CONFIG_REGISTRY": "http://127.0.0.1:9", "BUN_INSTALL_CACHE_DIR": str(tmp_path)}

        assert list_tools(plugin_root, offline) == tools_with()

    def test_MCPサーバーのハッシュが1文字だけ違っても_起動しない(self, tmp_path: Path):
        plugin_root = copy_plugin(tmp_path / "chatwork plugin")
        lockfile = plugin_root / "bun.lock"
        before, after = lockfile.read_text(encoding="utf-8").split('"sha512-CxTY', 1)
        lockfile.write_text(f'{before}"sha512-CxTZ{after}', encoding="utf-8")

        result = subprocess.run(start_command(plugin_root), encoding="utf-8", errors="replace",
                                env=plugin_env({"BUN_INSTALL_CACHE_DIR": str(tmp_path / "cache")}),
                                stdin=subprocess.DEVNULL, capture_output=True)

        assert result.returncode != 0
        assert "Integrity check failed" in result.stderr


class Testツールのスイッチ:
    def test_上流のすべてのツールが_常に使えるかスイッチのどれか1つに分類されている(self, plugin_root: Path):
        server = plugin_root / "node_modules" / "@chatwork" / "mcp-server" / "dist" / "index.js"

        response = request([shutil.which("bun"), str(server)], plugin_env({}), "tools/list", {})

        assert tool_names(response) == tools_with(*SWITCHES)

    @pytest.mark.parametrize("switch", SWITCHES)
    def test_スイッチは_環境変数があればそれを使い_なければプラグインの設定を使う(self, switch: str):
        name = f"CHATWORK_{switch.upper()}"

        assert MCP_SERVER["env"][name] == f"${{{name}:-${{user_config.{switch}}}}}"

    @pytest.mark.parametrize("switch", SWITCHES)
    def test_スイッチを1つだけオンにすると_そのツールだけが加わる(self, plugin_root: Path, switch: str):
        settings = {f"CHATWORK_{other.upper()}": str(other == switch).lower() for other in SWITCHES}

        assert list_tools(plugin_root, settings) == tools_with(switch)

    def test_オフのツールは_呼び出しも拒否する(self, plugin_root: Path):
        response = call_tool(plugin_root, "delete_room_message")

        assert "オフになっています" in response["error"]["message"]


class Testトークン:
    MISSING_TOKEN_MESSAGE = "CHATWORK_API_TOKEN is not set"

    def test_PCで設定していなければ_その旨を返す(self, plugin_root: Path):
        response = call_tool(plugin_root, "get_me")

        assert self.MISSING_TOKEN_MESSAGE in response["result"]["content"][0]["text"]

    def test_クラウドでは_設定していなくてもChatworkに接続する(self, plugin_root: Path):
        response = call_tool(plugin_root, "get_me", {"CLAUDE_CODE_REMOTE": "true"})

        assert self.MISSING_TOKEN_MESSAGE not in response["result"]["content"][0]["text"]
