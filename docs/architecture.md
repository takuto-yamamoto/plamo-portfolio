# アーキテクチャ

## 全体像

アプリは **静的な 1 枚の HTML ページ** と、**利用者自身のマシンで動く推論サーバー（Ollama）** の 2 つで構成される。サーバー側のコードは書いておらず、ページはブラウザから直接 Ollama の HTTP API を呼ぶ。

```mermaid
sequenceDiagram
  participant U as ユーザー
  participant P as 翻訳ページ（ブラウザ）
  participant J as pdf.js
  participant O as Ollama（PLaMo 3 Translate）

  U->>P: PDF をドロップ
  P->>J: テキストと座標を取得
  J-->>P: 文字のかたまり＋位置
  P->>P: 行 → 段落ブロックに整理
  P->>O: GET /api/tags（接続先とモデルの確認）
  loop 段落ごと
    P->>O: POST /api/generate（raw, stream）
    O-->>P: 訳文を少しずつ返す
    P->>P: 元の段落の位置に重ねて表示
  end
```

## コンポーネント

| コンポーネント | 置き場所 | 役割 |
|---|---|---|
| `index.html` | GitHub Pages | UI、PDF 解析、プロンプト生成、Ollama 呼び出し、表示 |
| pdf.js | CDN（jsDelivr） | PDF のテキスト抽出とページ描画。必要になったときに動的 import |
| Ollama（ノート PC） | `http://localhost:11434` | 2B モデルで翻訳。フォールバック用 |
| Ollama（デスクトップ PC） | Tailscale Serve の HTTPS アドレス | 8B モデルを GPU で翻訳。優先して使う |
| 自動起動の仕組み | 各 PC | ログイン時に Ollama を正しい設定で起動する |

## 接続先の自動切り替え

ページは「どこで翻訳するか」を次の 3 モードで持つ。

| モード | 試す順番 |
|---|---|
| 自動（既定） | デスクトップ PC → ノート PC |
| デスクトップ PC | デスクトップ PC のみ |
| ノート PC | ノート PC のみ |

1 か所ずつ `probe()` で状態を調べ、次の 4 つに分類する。

| 状態 | 判定方法 |
|---|---|
| `ok` | `/api/tags` が成功し、目的のモデルがある |
| `nomodel` | `/api/tags` は成功したが、モデルがない |
| `denied` | CORS 付きの通信は失敗、`mode: 'no-cors'` の通信は成功（＝サーバーは生きているが、オリジンが許可されていない） |
| `down` | どちらも失敗（＝サーバーが動いていない・届かない） |

`denied` と `down` を見分けることで、「起動していない」のか「設定が反映されていない」のかを利用者に示せる。

### 自動復帰とフェイルオーバー

- つながらない間は数秒おきに再試行し、つながった時点で自動的に「接続OK」になる
- 自動モードでノート PC を使っている間も、30 秒ごとにデスクトップ PC を確認し、起動していれば切り替える（将来の Wake-on-LAN を見越した設計）
- 翻訳の途中でデスクトップ PC への接続が切れた場合（ストリームの途中で切れた場合も含む）は、接続先を選び直し、**切れた段落から** ノート PC で訳し直す

## なぜ Tailscale Serve を使うか（Mixed Content 対策）

翻訳ページは GitHub Pages の **HTTPS** で配信される。ブラウザは HTTPS のページから HTTP の通信先へのリクエストをブロックする（Mixed Content）。ただし `localhost` は例外として許可されるので、ノート PC の Ollama には HTTP のままつながる。

デスクトップ PC は `localhost` ではないため、HTTP のままでは接続できない。そこで Tailscale Serve で **Tailscale 内部だけに見える HTTPS の入口** を作り、そこからデスクトップ PC 内の Ollama へ転送している。

```
ブラウザ（HTTPS のページ）
  ├─ http://localhost:11434            … localhost なので許可される
  └─ https://<machine>.<tailnet>.ts.net … Tailscale Serve → http://127.0.0.1:11434
```

## セキュリティの考え方

| 項目 | 対策 |
|---|---|
| 文章の外部送信 | 翻訳はすべて自分の端末上で行う。外部の API は使わない |
| 他サイトからの Ollama 利用 | Ollama の `OLLAMA_ORIGINS` で、翻訳ページのオリジンだけを許可 |
| デスクトップ PC の公開範囲 | Tailscale Serve は tailnet 内のみ（Funnel は使わない）。OS のファイアウォールで LAN からの直接接続は許可しない |
| 第三者による利用 | ページは誰でも開けるが、翻訳するには利用者自身の端末に Ollama・モデル・オリジン許可の設定が必要。ページ上にセットアップ手順は表示しない |
| 認証情報 | ページは API キーやパスワードを一切扱わない |

## 状態の保存

設定（用語集、テーマ、表示モード、接続先など）はブラウザの `localStorage` に 1 つの JSON（キー `plamo-settings`）として保存する。ページの更新やデプロイでは消えない。

## ファイル構成

```
.
├── index.html          # アプリ本体（HTML / CSS / JS を 1 ファイルに）
├── docs/               # 設計ドキュメント
└── tests/              # モックサーバーと E2E テスト
```
