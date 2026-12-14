// Kleiner Webserver für die Browser-Tests: liefert das Repository aus, /smartlists-files/ ist www/ der Integration
// (wie in Home Assistant – dort liegen die nachgeladenen Sprachdateien).
const http = require("http");
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..", "..");
const TYPES = { ".js": "text/javascript", ".json": "application/json", ".html": "text/html; charset=utf-8" };

function serve() {
  const server = http.createServer((req, res) => {
    const u = decodeURIComponent(req.url.split("?")[0]);
    const file = path.join(ROOT, u.startsWith("/smartlists-files/") ? path.join("custom_components/smartlists/www", u.slice(18)) : u);
    if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((ok) => server.listen(0, "127.0.0.1", () => ok({
    base: `http://127.0.0.1:${server.address().port}/tests/browser/list.html`,
    close: () => server.close(),
  })));
}

module.exports = { serve };
