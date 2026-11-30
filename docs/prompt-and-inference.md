# プロンプトと推論

## モデル

[PLaMo 3 Translate](https://huggingface.co/collections/pfnet/plamo-3-translate)（Preferred Networks）は翻訳専用の LLM で、0.8B / 2B / 8B / 31B のサイズがある。日本語・英語を含む 53 言語に対応。

| マシン | モデル | 量子化 | サイズ | 選んだ理由 |
|---|---|---|---|---|
| ノート PC（M1・メモリ 8GB） | 2B | Q4_K_M | 約 1.8GB | macOS が GPU に割り当てられるのは 8GB のうち 5GB 程度。8B（5.3GB）は作業用メモリを含めると収まらない |
| デスクトップ PC（RTX 4060 Ti・VRAM 8GB） | 8B | Q4_K_M | 約 5.3GB | VRAM に収まる最大の構成。2B より訳の精度が高い |

## プロンプト形式（PFML3）

チャット形式ではなく、モデル独自のタグ形式の文字列を組み立て、Ollama の `raw: true` でそのまま渡している。チャットテンプレートを経由しないので、文脈や用語集などのオプションを確実に指定できる。

```
<|plamo:tag|>dataset<|plamo:msg|>translation
<|plamo:tag|>context<|plamo:msg|>{直前の段落}
<|plamo:tag|>glossary<|plamo:index|>{英語}<|plamo:item|>{訳語}...
<|plamo:tag|>input<|plamo:msg|>{訳したい文章}
<|plamo:tag|>output<|plamo:key|>lang<|plamo:val|>ja<|plamo:key|>form<|plamo:val|>plain<|plamo:msg|>
```

（実際は改行を入れず 1 行につなげる）

| 要素 | 使い方 |
|---|---|
| `context` | 直前の段落の末尾 600 文字。代名詞や話の流れを正しく訳すため（設定でオフにできる） |
| `glossary` | 利用者が登録した用語集のうち、**その段落に出てくる用語だけ** を渡す。全部渡すとプロンプトが長くなり、無関係な用語に引っぱられるため |
| `lang` | 訳す先の言語（日本語 `ja` / 英語 `en`） |
| `form` | 文体。`plain`（である調）／`polite`（です・ます調）。日本語に訳すときだけ付ける |

入力にタグと同じ文字列（`<|plamo:...|>`）が含まれていた場合は、プロンプトを壊さないよう取り除いてから組み立てる。

## Ollama の呼び出し

`POST /api/generate`

| パラメーター | 値 | 理由 |
|---|---|---|
| `raw` | `true` | 上の PFML3 をテンプレートなしでそのまま渡す |
| `stream` | `true` | 訳文を少しずつ表示して、待ち時間を短く感じさせる |
| `temperature` | `0` | 翻訳は毎回同じ結果が望ましい |
| `num_ctx` | `4096` | 段落単位なので十分。メモリ 8GB のマシンでも KV キャッシュを抑えられる |
| `num_predict` | `2048` | 訳文が途中で切れない上限 |
| `stop` | `<|plamo:tag|>`, `<|plamo:bos|>` | 訳文の後に次のタグを生成し始めたら止める |
| `keep_alive` | `15m` | 続けて翻訳するときにモデルの読み込みをくり返さない。使わなければ 15 分でメモリから外れる |

ストリームは改行区切りの JSON（NDJSON）で返ってくるので、`ReadableStream` で読みながら行ごとに `response` をつなげる。

## 翻訳の進め方

- 段落を **1 つずつ順番に** 訳す。並列にしないのは、ローカルの GPU では並列にしても速くならず、メモリだけ増えるため
- 「止める」ボタンは `AbortController` で通信を切る
- 訳し終えた段落は個別に「再翻訳」できる
- 接続エラーは「接続できない」と「それ以外（モデルのエラーなど）」に分ける。接続エラーのときだけ接続先を選び直して続きを訳す（→ [architecture.md](architecture.md)）
