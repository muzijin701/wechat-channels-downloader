"""Offline packaged-entry check; no real account or application data is used."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import httpx
from playwright.async_api import BrowserContext, Route
from textual.pilot import Pilot
from textual.widgets import Input

from .app import DownloaderApp
from .paths import DataLocation


async def smoke(*, terminal: bool = False) -> None:
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder)
        data_dir = program / "data"
        data_dir.mkdir()
        (data_dir / "session.json").write_text(json.dumps({
            "cookies": [{"name": "session", "value": "offline-fixture", "domain": "yuanbao.tencent.com",
                         "path": "/", "expires": -1, "httpOnly": True, "secure": True, "sameSite": "Lax"}],
            "origins": [],
        }), encoding="utf-8")
        location = DataLocation(root=data_dir, source="portable", program_dir=program)

        async def setup(context: BrowserContext) -> None:
            async def route(request: Route) -> None:
                await request.fulfill(content_type="text/html", body="<html></html>")
            await context.route("**/*", route)

        def external(request: httpx.Request) -> httpx.Response:
            if request.url.path != "/api/getuserinfo":
                raise AssertionError("Unexpected external request in offline smoke test")
            return httpx.Response(200, json={"userId": "offline-fixture", "anonUser": {"isAnon": False}})

        app = DownloaderApp(location=location, transport=httpx.MockTransport(external), browser_setup=setup)

        async def check(pilot: Pilot[Any]) -> None:
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert not app.query_one(Input).disabled, "Packaged browser/TUI failed to reach link input"
            assert location.config_path.is_file(), "Default config.json was not created in offline smoke test"
            if terminal:
                await pilot.click("#theme-mode")
                await pilot.press("home", "down", "down", "enter", "tab", "tab", "w", "x", "home")
                await pilot.pause()
                field = app.query_one(Input)
                assert app.theme == "channels-dark", "Terminal theme selector did not switch"
                saved = json.loads(location.config_path.read_text(encoding="utf-8"))
                assert saved["ui"]["appearance"] == "dark", "config.json did not persist theme selection"
                assert field.value == "wx", "Terminal input lost normal text editing"
                assert app.native_cursor_position() == field.content_region.offset, "Native caret is misplaced"
                await pilot.press("ctrl+q")

        if terminal:
            await app.run_async(auto_pilot=check, size=(100, 40))
        else:
            async with app.run_test(size=(100, 40)) as pilot:
                await check(pilot)
