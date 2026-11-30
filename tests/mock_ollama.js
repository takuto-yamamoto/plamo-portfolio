// Ollama のふりをするテスト用サーバー。
// - Ollama と同じように、許可したオリジンにだけ CORS ヘッダーを返す
// - /api/tags でモデル一覧を返す
// - /api/generate でダミーの訳文を NDJSON でストリーミングする
//
// 環境変数:
//   PORT   待ち受けポート（既定 11434）
//   MODEL  /api/tags で返すモデル名
//   ORIGIN 許可するオリジン（既定 http://localhost:8000）
//   DELAY  ストリームの 1 チャンクごとの待ち時間 ms（既定 4）
//   LOG    受けたリクエストを書き出すファイル（任意）
const http = require('http');
const fs = require('fs');

const PORT = +(process.env.PORT || 11434);
const MODEL = process.env.MODEL || 'hf.co/pfnet/plamo-3-translate-2b-GGUF:Q4_K_M';
const ALLOWED = process.env.ORIGIN || 'http://localhost:8000';
const DELAY = +(process.env.DELAY || 4);
const LOG = process.env.LOG;

http.createServer((req, res) => {
  const origin = req.headers.origin;
  if (origin === ALLOWED) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    res.setHeader('Access-Control-Allow-Methods', 'GET,POST,OPTIONS');
  }
  if (req.method === 'OPTIONS') { res.writeHead(origin === ALLOWED ? 204 : 403); return res.end(); }

  if (req.url === '/api/tags') {
    res.setHeader('Content-Type', 'application/json');
    return res.end(JSON.stringify({ models: [{ name: MODEL }] }));
  }
  if (req.url === '/api/version') {
    res.setHeader('Content-Type', 'application/json');
    return res.end(JSON.stringify({ version: 'mock' }));
  }

  if (req.url === '/api/generate') {
    let body = '';
    req.on('data', (c) => (body += c));
    req.on('end', () => {
      const j = JSON.parse(body);
      if (LOG) fs.appendFileSync(LOG, `${PORT} ${j.model}\n`);
      const input = j.prompt.split('<|plamo:tag|>input<|plamo:msg|>')[1].split('<|plamo:tag|>')[0];
      // 入力の長さに比例した長さのダミーの日本語を返す
      const base = 'これは翻訳された日本語の文章で、注意機構とベースラインを比較している。';
      let t = '';
      while (t.length < input.length * 0.55) t += base;
      t = t.slice(0, Math.max(6, Math.floor(input.length * 0.55)));
      const chunks = t.match(/.{1,6}/g);
      res.setHeader('Content-Type', 'application/x-ndjson');
      let i = 0;
      const timer = setInterval(() => {
        if (i < chunks.length) res.write(JSON.stringify({ response: chunks[i++], done: false }) + '\n');
        else { res.end(JSON.stringify({ response: '', done: true }) + '\n'); clearInterval(timer); }
      }, DELAY);
    });
    return;
  }
  res.writeHead(404); res.end();
}).listen(PORT, () => console.log(`mock ollama on :${PORT} (${MODEL})`));
