# テスト

実際の LLM を使わずに、ページの動きを確かめるための E2E テスト。

## 仕組み

- **`mock_ollama.js`**：Ollama のふりをする Node.js サーバー。Ollama と同じく、許可したオリジンにだけ CORS ヘッダーを返し、`/api/generate` では入力の長さに比例したダミーの日本語を NDJSON でストリーミングする
- **`make_sample_pdf.py`**：見出し・本文・数式・References を含む、2 段組みの論文風 PDF を作る
- **`e2e.py`**：Playwright で Chromium を動かし、ページを操作して結果を確かめる。pdf.js は CDN の代わりにローカルのファイルを返すようにしている

モックを 2 つ（ノート PC 役：2B、デスクトップ PC 役：8B）立てることで、接続先の自動切り替えと、翻訳途中に片方を止めたときのフェイルオーバーを再現できる。

## テストしていること

| # | 内容 |
|---|---|
| 1 | 2 段組み PDF を読み込み、全段落が訳され、訳文の枠が重ねて表示される |
| 2 | デスクトップ PC 役が落ちている間はノート PC 役を使い、起動したら切り替わる |
| 3 | デスクトップ PC 役で翻訳中に止めても、ノート PC 役に切り替えて全段落が訳される |
| 4 | 接続先を固定したとき、落ちている側は「未接続」と表示される |
| - | ページで JavaScript のエラーが出ない |

## 実行方法

```bash
# 準備（初回のみ）
cd tests
npm install pdfjs-dist@4.10.38
pip install playwright reportlab
playwright install chromium
python3 make_sample_pdf.py
cd ..

# ページを配信（別のターミナルで）
python3 -m http.server 8000

# テスト
python3 tests/e2e.py
# Playwright の Chromium の代わりに手元の Chrome を使う場合
CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" python3 tests/e2e.py
```

## 実際の LLM での確認

モックでは訳文の質はわからないので、訳の品質・速度は実機（ノート PC の 2B、デスクトップ PC の 8B）で確認している。
