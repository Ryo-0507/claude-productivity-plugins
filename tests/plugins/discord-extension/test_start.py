import json
import os
import shutil
import subprocess
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins" / "discord-extension"
MCP_SERVER = json.loads((PLUGIN_ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["discord-extension"]
REDIRECT = Path(__file__).with_name("redirect_to_fake_discord.ts")
GUILD_ID = "100"
MAX_ATTEMPTS = 5


class FakeDiscord(ThreadingHTTPServer):
    """届いたリクエストを記録し、登録した応答を順に返す。最後の応答は繰り返す。"""

    def __init__(self):
        super().__init__(("127.0.0.1", 0), FakeDiscordHandler)
        self.requests: list[tuple[str, dict[str, list[str]]]] = []
        self.authorizations: list[str] = []
        self.responses: list[tuple[int, object]] = [(200, {"total_results": 0, "messages": []})]


class FakeDiscordHandler(BaseHTTPRequestHandler):
    server: FakeDiscord

    def do_GET(self):
        url = urlsplit(self.path)
        self.server.requests.append((url.path, parse_qs(url.query)))
        self.server.authorizations.append(self.headers["Authorization"])
        responses = self.server.responses
        status, body = responses.pop(0) if len(responses) > 1 else responses[0]
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


def start_command(plugin_root: Path) -> list[str]:
    args = [arg.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin_root)) for arg in MCP_SERVER["args"]]
    return [shutil.which(MCP_SERVER["command"]), *args]


def plugin_env(settings: dict[str, str]) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items()
           if name not in ("DISCORD_BOT_TOKEN", "CLAUDE_CODE_REMOTE")}
    return {**env, **settings}


def request(command: list[str], env: dict[str, str], method: str, params: dict) -> dict:
    """MCP サーバーを起動し、1 つだけリクエストを送って、結果を返す。"""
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
                return response["result"]
    raise RuntimeError(f"{method} に応答せずに終了しました")


def list_tools(plugin_root: Path, settings: dict[str, str] | None = None) -> list[str]:
    result = request(start_command(plugin_root), plugin_env(settings or {}), "tools/list", {})
    return sorted(tool["name"] for tool in result["tools"])


@pytest.fixture(scope="module")
def plugin_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    destination = tmp_path_factory.mktemp("取得済み") / "discord extension"
    plugin_root = shutil.copytree(PLUGIN_ROOT, destination, ignore=shutil.ignore_patterns("node_modules"))
    list_tools(plugin_root)
    return plugin_root


@pytest.fixture
def discord() -> Iterator[FakeDiscord]:
    with FakeDiscord() as server:
        Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        yield server
        server.shutdown()


class Plugin:
    def __init__(self, root: Path, discord: FakeDiscord):
        self.command = [shutil.which("bun"), "--preload", str(REDIRECT), str(root / "src" / "main.ts")]
        self.fake_discord = {"FAKE_DISCORD_URL": f"http://127.0.0.1:{discord.server_port}", "NO_PROXY": "127.0.0.1"}

    def call(self, name: str, arguments: dict, settings: dict[str, str] | None = None) -> tuple[bool, str]:
        """ツールを呼び出し、成功したかどうかと、返ってきた文章を返す。"""
        env = plugin_env({**self.fake_discord, **(settings or {"DISCORD_BOT_TOKEN": "token"})})
        result = request(self.command, env, "tools/call", {"name": name, "arguments": arguments})
        return not result.get("isError", False), result["content"][0]["text"]

    def search(self, **arguments) -> tuple[bool, str]:
        return self.call("search_messages", {"guildId": GUILD_ID, **arguments})


@pytest.fixture
def plugin(plugin_root: Path, discord: FakeDiscord) -> Plugin:
    return Plugin(plugin_root, discord)


class Test起動:
    def test_決めたツールだけを提供する(self, plugin_root: Path):
        assert list_tools(plugin_root) == ["list_channels", "search_members", "search_messages"]

    def test_2回目からは_取得せずに起動する(self, plugin_root: Path, tmp_path: Path):
        offline = {"BUN_CONFIG_REGISTRY": "http://127.0.0.1:9", "BUN_INSTALL_CACHE_DIR": str(tmp_path)}

        assert list_tools(plugin_root, offline)


class Testメッセージの検索:
    def test_条件を指定しなければ_新しい順の1ページ目を検索する(self, plugin: Plugin, discord: FakeDiscord):
        plugin.search()

        assert discord.requests == [(f"/api/v10/guilds/{GUILD_ID}/messages/search", {
            "limit": ["25"], "offset": ["0"], "sort_by": ["timestamp"], "sort_order": ["desc"]})]

    def test_絞り込みの条件を_Discordの形にして渡す(self, plugin: Plugin, discord: FakeDiscord):
        plugin.search(keyword="会議 メモ", channelIds=["1", "2"], authorIds=["3", "4"], has=["file", "link"])

        _, params = discord.requests[0]
        assert params["content"] == ["会議 メモ"]
        assert params["channel_id"] == ["1", "2"]
        assert params["author_id"] == ["3", "4"]
        assert params["has"] == ["file", "link"]

    @pytest.mark.parametrize(("sort", "expected"), [
        ("oldest", {"sort_by": ["timestamp"], "sort_order": ["asc"]}),
        ("relevance", {"sort_by": ["relevance"]}),
    ])
    def test_並び順を_Discordの形にして渡す(self, plugin: Plugin, discord: FakeDiscord, sort: str, expected: dict):
        plugin.search(sort=sort)

        _, params = discord.requests[0]
        assert {name: value for name, value in params.items() if name.startswith("sort_")} == expected

    @pytest.mark.parametrize(("moment", "min_id", "max_id"), [
        ("2015-01-01T00:00:00Z", "0", "0"),
        ("2015-01-01T00:00:00.001Z", "4194303", "4194304"),
        ("2015-01-01T09:00:00.001+09:00", "4194303", "4194304"),
        ("2014-12-31T23:59:59.999Z", "0", "0"),
    ])
    def test_期間は_開始の日時を含み_終了の日時を含まない(
            self, plugin: Plugin, discord: FakeDiscord, moment: str, min_id: str, max_id: str):
        plugin.search(**{"from": moment, "to": moment})

        _, params = discord.requests[0]
        assert (params["min_id"], params["max_id"]) == ([min_id], [max_id])

    @pytest.mark.parametrize(("page", "offset"), [(1, "0"), (2, "25"), (400, "9975")])
    def test_ページを_読み飛ばす件数に直す(self, plugin: Plugin, discord: FakeDiscord, page: int, offset: str):
        plugin.search(page=page)

        assert discord.requests[0][1]["offset"] == [offset]

    @pytest.mark.parametrize("arguments", [
        {"page": 0}, {"page": 401}, {"from": "2026-12-01"}, {"guildId": "../users"}, {"channelIds": ["general"]},
    ])
    def test_受け付けない条件では_Discordに問い合わせない(self, plugin: Plugin, discord: FakeDiscord, arguments: dict):
        succeeded, _ = plugin.search(**arguments)

        assert not succeeded
        assert discord.requests == []

    def test_見つかったメッセージの_本文と投稿者と日時とリンクを返す(self, plugin: Plugin, discord: FakeDiscord):
        named = {"id": "7", "username": "taro", "global_name": "太郎"}
        unnamed = {"id": "8", "username": "hook", "global_name": None}
        message = {"channel_id": "5", "timestamp": "2026-12-01T00:00:00+00:00"}
        discord.responses = [(200, {"total_results": 30, "messages": [
            [{**message, "id": "10", "content": "こんにちは", "author": named}],
            [{**message, "id": "9", "content": "", "author": unnamed}],
        ]})]

        assert plugin.search() == (True, "\n\n".join([
            "全 30 件のうち、1 ページ目の 2 件",
            f"太郎 2026-12-01T00:00:00.000Z https://discord.com/channels/{GUILD_ID}/5/10\nこんにちは",
            f"hook 2026-12-01T00:00:00.000Z https://discord.com/channels/{GUILD_ID}/5/9\n（本文なし）",
        ]))


class Testチャンネルの一覧:
    def test_サーバーごとに_カテゴリーを除いたチャンネルを返す(self, plugin: Plugin, discord: FakeDiscord):
        discord.responses = [
            (200, [{"id": GUILD_ID, "name": "開発"}]),
            (200, [{"id": "1", "name": "カテゴリー", "type": 4}, {"id": "2", "name": "雑談", "type": 0}]),
        ]

        assert plugin.call("list_channels", {}) == (True, f"サーバー：開発（ID: {GUILD_ID}）\n- 雑談（ID: 2）")


class Testメンバーの検索:
    def test_ニックネーム_表示名_ユーザー名の順に使う(self, plugin: Plugin, discord: FakeDiscord):
        discord.responses = [(200, [
            {"nick": "たろちゃん", "user": {"id": "1", "username": "taro", "global_name": "太郎"}},
            {"nick": None, "user": {"id": "2", "username": "taro2", "global_name": "太郎2"}},
            {"nick": None, "user": {"id": "3", "username": "taro3", "global_name": None}},
        ])]

        result = plugin.call("search_members", {"guildId": GUILD_ID, "name": "た"})

        assert result == (True, "- たろちゃん（ID: 1）\n- 太郎2（ID: 2）\n- taro3（ID: 3）")
        assert discord.requests == [(f"/api/v10/guilds/{GUILD_ID}/members/search", {"query": ["た"], "limit": ["100"]})]


class TestDiscordの応答:
    FOUND = (200, {"total_results": 0, "messages": []})
    INDEX_NOT_READY = (202, {"code": 110000, "retry_after": 0})
    RATE_LIMITED = (429, {"retry_after": 0.1})

    @pytest.mark.parametrize("wait", [INDEX_NOT_READY, RATE_LIMITED])
    def test_待つように言われたら_上限の回数まで試す(self, plugin: Plugin, discord: FakeDiscord, wait: tuple):
        discord.responses = [wait] * (MAX_ATTEMPTS - 1) + [self.FOUND]

        succeeded, _ = plugin.search()

        assert succeeded
        assert len(discord.requests) == MAX_ATTEMPTS

    def test_上限の回数まで試しても待つように言われたら_あきらめる(self, plugin: Plugin, discord: FakeDiscord):
        discord.responses = [self.RATE_LIMITED]

        succeeded, text = plugin.search()

        assert not succeeded
        assert "時間をおいて" in text
        assert len(discord.requests) == MAX_ATTEMPTS

    def test_エラーは_内容をそのまま伝える(self, plugin: Plugin, discord: FakeDiscord):
        discord.responses = [(403, {"message": "Missing Access"})]

        succeeded, text = plugin.search()

        assert not succeeded
        assert "403" in text and "Missing Access" in text


class Testトークン:
    def test_設定したトークンを_Botのトークンとして送る(self, plugin: Plugin, discord: FakeDiscord):
        plugin.call("list_channels", {}, {"DISCORD_BOT_TOKEN": "secret"})

        assert discord.authorizations[0] == "Bot secret"

    def test_PCで設定していなければ_その旨を返す(self, plugin: Plugin, discord: FakeDiscord):
        succeeded, text = plugin.call("list_channels", {}, {"DISCORD_BOT_TOKEN": ""})

        assert not succeeded
        assert "設定されていません" in text
        assert discord.requests == []

    def test_クラウドでは_設定していなくてもDiscordに接続する(self, plugin: Plugin, discord: FakeDiscord):
        plugin.call("list_channels", {}, {"DISCORD_BOT_TOKEN": "", "CLAUDE_CODE_REMOTE": "true"})

        assert len(discord.authorizations) == 1
