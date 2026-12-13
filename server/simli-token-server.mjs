// Minimal Render Web Service template for enabling ~$0.01/min Simli live streaming later.
// Not used while running on Render's free Static Site.
// Run locally: SIMLI_API_KEY=... SIMLI_FACE_ID=... node server/simli-token-server.mjs
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PORT = Number(process.env.PORT || 3000);
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.mp4': 'video/mp4',
  '.json': 'application/json',
  '.js': 'application/javascript',
};

const server = http.createServer(async (req, res) => {
  if (req.method === 'POST' && req.url === '/api/simli-token') {
    if (!process.env.SIMLI_API_KEY || !process.env.SIMLI_FACE_ID) {
      res.writeHead(500, { 'Content-Type': 'application/json' });
      return res.end(JSON.stringify({ error: 'SIMLI_API_KEY and SIMLI_FACE_ID must be set' }));
    }
    const r = await fetch('https://api.simli.ai/startAudioToVideoSession', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        apiKey: process.env.SIMLI_API_KEY,
        faceId: process.env.SIMLI_FACE_ID,
        isJPG: false,
        syncAudio: true,
        handleSilence: true,
      }),
    });
    const data = await r.text();
    res.writeHead(r.status, { 'Content-Type': 'application/json' });
    return res.end(data);
  }

  const reqPath = (req.url || '/').split('?')[0];
  const rel = reqPath === '/' ? 'index.html' : reqPath.replace(/^\/+/, '');
  const full = path.resolve(ROOT, rel);
  if (!full.startsWith(ROOT) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    res.writeHead(404);
    return res.end('Not found');
  }
  const ext = path.extname(full);
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(full).pipe(res);
});

server.listen(PORT, () => console.log(`Miss Lily live server listening on :${PORT}`));
