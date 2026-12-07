// Public certificate response shape documented by Firebase ID-token verification.
const http = require('http');
const fs = require('fs');
const path = require('path');
http.createServer((req, res) => {
  if (req.method === 'GET' && req.url === '/certs') {
    const fixture = path.resolve(__dirname, '../../../.pytest_cache/google-certs.json');
    if (!fs.existsSync(fixture)) { res.writeHead(503); res.end('{}'); return; }
    res.writeHead(200, {'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=60'});
    res.end(fs.readFileSync(fixture));
  } else { res.writeHead(501); res.end('{}'); }
}).listen(process.env.PORT);
