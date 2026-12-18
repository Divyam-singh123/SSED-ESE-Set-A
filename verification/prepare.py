from pathlib import Path
p = Path('frontend/src/main.jsx')
p.write_text(p.read_text().replace('http://localhost:3000', ''))
p = Path('frontend/vite.config.js')
if not p.exists() or not p.read_text().strip():
    p.write_text('export default {}\n')
p = Path('backend/src/server.js')
s = p.read_text()
if '/demo-503' not in s:
    assert 'async function initDb()' in s
    s = s.replace('async function initDb()', """app.get('/demo-503', (req,res) => {
  if (req.socket.remoteAddress !== '127.0.0.1') return res.sendStatus(404);
  res.status(503).send('Controlled local alert test');
});
async function initDb()""")
p.write_text(s)
