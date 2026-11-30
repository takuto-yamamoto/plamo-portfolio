"""翻訳ページの E2E テスト（Playwright + Ollama モック）。

確認すること
  1. レイアウト翻訳：2 段組み PDF を読み込み、全段落が訳され、エラーが出ない
  2. 接続先の自動切り替え：デスクトップ PC 役のモックが起動したら切り替わる
  3. フェイルオーバー：翻訳の途中でデスクトップ PC 役を止めても、全段落が訳される
  4. 接続先を固定したときに、落ちている側は「未接続」と表示される

前提
  - リポジトリのルートで `python3 -m http.server 8000` を起動しておく
  - `npm install pdfjs-dist@4.10.38`（tests/ で実行。CDN の代わりにローカルの pdf.js を使う）
  - `python3 tests/make_sample_pdf.py` で tests/sample.pdf を作っておく
  - `pip install playwright && playwright install chromium`

使い方: python3 tests/e2e.py
"""
import asyncio
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
PDFJS = HERE / "node_modules" / "pdfjs-dist" / "build"
SAMPLE = HERE / "sample.pdf"
PAGE = "http://localhost:8000/index.html"
LOG = Path(tempfile.gettempdir()) / "plamo-mock-requests.log"

LAPTOP_MODEL = "hf.co/pfnet/plamo-3-translate-2b-GGUF:Q4_K_M"
DESKTOP_MODEL = "hf.co/pfnet/plamo-3-translate-8b-GGUF:Q4_K_M"

failures = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        failures.append(msg)


def start_mock(port, model, delay):
    env = dict(os.environ, PORT=str(port), MODEL=model, DELAY=str(delay), LOG=str(LOG))
    p = subprocess.Popen(["node", str(HERE / "mock_ollama.js")], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    return p


async def status(pg):
    return await pg.text_content("#statusText")


async def main():
    LOG.write_text("")
    laptop = start_mock(11434, LAPTOP_MODEL, 4)
    desktop = None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
            ctx = await browser.new_context(viewport={"width": 1440, "height": 900})

            async def serve_pdfjs(route):
                name = route.request.url.split("/")[-1]
                await route.fulfill(path=str(PDFJS / name), content_type="text/javascript")
            await ctx.route("https://cdn.jsdelivr.net/**", serve_pdfjs)

            pg = await ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))

            print("[1] レイアウト翻訳")
            await pg.goto(PAGE)
            await pg.wait_for_timeout(1000)
            check("接続OK" in await status(pg), "ノート PC 役に接続する")
            await pg.set_input_files("#file", str(SAMPLE))
            await pg.wait_for_function("document.querySelector('#pdfInfo').textContent.includes('ページ')")
            await pg.click("#go")
            await pg.wait_for_function("document.querySelector('#fabStop').hidden", timeout=60000)
            prog = await pg.text_content("#progress")
            done, total = [int(x) for x in prog.split(" 段落")[0].split(" / ")]
            check(total > 0 and done == total, f"全段落が訳される（{prog}）")
            overlays = await pg.evaluate("document.querySelectorAll('#layoutView .ov').length")
            check(overlays > 0, f"訳文の枠が重ねて表示される（{overlays} 個）")

            print("[2] 接続先の自動切り替え")
            await pg.click("#back")
            await pg.click("#settingsBtn")
            await pg.click("details summary")
            await pg.fill("#pcUrl", "http://localhost:11500")
            await pg.click("#closeSettings")
            await pg.wait_for_timeout(5500)
            check("Mac" in await status(pg), "デスクトップ PC 役が落ちている間はノート PC を使う")
            desktop = start_mock(11500, DESKTOP_MODEL, 60)
            await pg.click("#status")
            await pg.wait_for_timeout(1500)
            check("自宅PC" in await status(pg), "デスクトップ PC 役が起動したら切り替わる")

            print("[3] 翻訳途中のフェイルオーバー")
            await pg.click("#go")
            await pg.wait_for_timeout(2500)
            check("自宅PC" in await status(pg), "デスクトップ PC 役で翻訳を始める")
            desktop.kill()
            desktop = None
            await pg.wait_for_function("document.querySelector('#fabStop').hidden", timeout=90000)
            prog = await pg.text_content("#progress")
            done, total = [int(x) for x in prog.split(" 段落")[0].split(" / ")]
            errs = await pg.evaluate("window.__plamo.items.filter(x => x.state === 'error').length")
            check(done == total and errs == 0, f"途中で落ちても全段落が訳される（{prog}, エラー {errs}）")
            check("Mac" in await status(pg), "ノート PC に切り替わっている")

            print("[4] 接続先の固定")
            await pg.click("#backendBtn")  # 自動 → 自宅PC
            await pg.wait_for_timeout(5000)
            check("未接続" in await status(pg), "落ちているデスクトップ PC に固定すると「未接続」")
            await pg.click("#backendBtn")  # → Mac
            await pg.wait_for_timeout(1500)
            check("Mac" in await status(pg), "ノート PC に固定すると接続OK")
            await pg.click("#backendBtn")  # → 自動に戻す

            check(not errors, f"ページで JavaScript エラーが出ない {errors or ''}")
            await browser.close()
    finally:
        laptop.kill()
        if desktop:
            desktop.kill()

    print("リクエスト数（ポート モデル）:", dict(Counter(l for l in LOG.read_text().splitlines() if l)))
    print("\n結果:", "すべて成功" if not failures else f"{len(failures)} 件失敗")
    sys.exit(1 if failures else 0)


asyncio.run(main())
