# PLaMo 論文翻訳

**英語論文の PDF を、レイアウトを保ったまま日本語に置き換えて表示する、ローカル LLM の翻訳 Web アプリ。**

A browser-based, layout-preserving PDF translator for academic papers, powered by a locally hosted LLM (PLaMo 3 Translate via Ollama). No cloud API, no per-use cost.

![レイアウト翻訳の画面](docs/images/layout-view.png)

---

## 特徴

- **レイアウトをそのままにした翻訳**：PDF のページを描き、段落があった位置に訳文を重ねる。原文のページと左右に並べて見比べられる
- **完全ローカル・無料**：翻訳は自分のマシン上の LLM が行い、文章を外部のサービスに送らない
- **自宅の GPU PC への自動切り替え**：外出先のノート PC から、自宅のデスクトップ PC の GPU に翻訳させる。自宅 PC が落ちていればノート PC 上のモデルに自動で切り替え、翻訳の途中で落ちても続きから訳す
- **ビルド不要の 1 ファイル構成**：HTML・CSS・JavaScript を `index.html` 1 つにまとめ、GitHub Pages で配信
- **論文向けの細かい配慮**：2 段組みの段落分割、見出しの判定、数式・ページ番号の除外、References 以降のスキップ、用語集による訳語の統一、直前の段落を文脈として渡す機能
- **読みやすさ**：ライト（生成り色）／ダーク／OS に合わせる、のテーマ切り替え。訳だけ表示・テキスト表示・印刷（PDF 保存）・Markdown 書き出し

## 画面

| レイアウト表示（原文と並べる） | テキスト表示（ダーク） |
|---|---|
| ![](docs/images/layout-view.png) | ![](docs/images/text-view-dark.png) |

## 技術スタック

| 分類 | 使ったもの |
|---|---|
| フロントエンド | HTML / CSS / JavaScript（ES Modules、フレームワーク・ビルドなし） |
| PDF 処理 | [pdf.js](https://mozilla.github.io/pdf.js/)（テキストと座標の抽出、ページの描画） |
| 翻訳モデル | [PLaMo 3 Translate](https://huggingface.co/collections/pfnet/plamo-3-translate)（Preferred Networks）2B / 8B、GGUF 量子化版 |
| 推論サーバー | [Ollama](https://ollama.com)（`/api/generate` を raw モード・ストリーミングで利用） |
| ネットワーク | [Tailscale](https://tailscale.com)（自分の端末間の VPN）＋ Tailscale Serve（HTTPS 化） |
| ホスティング | GitHub Pages |
| テスト | Playwright（Python）＋ Node.js 製の Ollama モックサーバー |

## 構成

```mermaid
flowchart LR
  subgraph Browser["ノート PC のブラウザ"]
    UI["index.html<br/>(GitHub Pages)"]
    PDFJS["pdf.js"]
  end
  subgraph Laptop["ノート PC"]
    OL1["Ollama<br/>PLaMo 3 Translate 2B"]
  end
  subgraph Desktop["自宅デスクトップ PC (GPU)"]
    TS["Tailscale Serve<br/>(HTTPS)"]
    OL2["Ollama<br/>PLaMo 3 Translate 8B"]
  end
  UI --> PDFJS
  UI -- "優先" --> TS --> OL2
  UI -- "フォールバック<br/>(localhost)" --> OL1
```

詳しくは [docs/architecture.md](docs/architecture.md)。

## ドキュメント

| ファイル | 内容 |
|---|---|
| [docs/architecture.md](docs/architecture.md) | 全体の構成、データの流れ、接続先の自動切り替え、セキュリティの考え方 |
| [docs/pdf-layout-translation.md](docs/pdf-layout-translation.md) | PDF から段落を取り出し、訳文を元の位置に重ねる仕組み |
| [docs/prompt-and-inference.md](docs/prompt-and-inference.md) | PLaMo 3 Translate へのプロンプト形式と、推論パラメーターの選び方 |
| [docs/design-decisions.md](docs/design-decisions.md) | 技術選定と設計判断の理由 |
| [docs/dev-log.md](docs/dev-log.md) | 開発中に詰まった問題と、その原因・解決方法 |
| [docs/roadmap.md](docs/roadmap.md) | 今後やりたいこと |
| [tests/README.md](tests/README.md) | モックサーバーと Playwright を使った E2E テスト |

## 動作環境（開発時）

- ノート PC：Apple Silicon（M1）・メモリ 8GB → PLaMo 3 Translate **2B**（Q4_K_M, 約 1.8GB）
- デスクトップ PC：Windows・GeForce RTX 4060 Ti（VRAM 8GB）→ PLaMo 3 Translate **8B**（Q4_K_M, 約 5.3GB）
- ブラウザ：Google Chrome

> 個人利用のツールのため、セットアップ手順は公開していません。

## ライセンス・クレジット

- 翻訳モデル PLaMo 3 Translate は Preferred Networks による [PLaMo Community License](https://huggingface.co/pfnet/plamo-3-translate-2b-GGUF) で提供されています。本リポジトリはモデルを含まず、利用者が各自で入手する形です
- pdf.js は Apache License 2.0
- レイアウトを保った PDF 翻訳というアイデアは、既存のサービスやオープンソース（例：PDFMathTranslate）でも実装されています。本リポジトリは個人の学習・利用目的で一から実装したものです
