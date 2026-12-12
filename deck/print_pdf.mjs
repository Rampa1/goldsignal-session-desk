// Print deck/deck.html to PDF with headless Edge over the DevTools protocol (one 1280x720 page per slide).
// Usage (repository root): node deck/print_pdf.mjs   (Edge must be running with --remote-debugging-port=9333)
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
const url = pathToFileURL(resolve("deck/deck.html")).href;
const out = resolve("deck/GoldSignal_Session_Desk_deck.pdf");
const list = await (await fetch("http://127.0.0.1:9333/json/new?about:blank", { method: "PUT" })).json();
const ws = new WebSocket(list.webSocketDebuggerUrl);
let id = 0; const pending = new Map();
ws.onmessage = (m) => { const j = JSON.parse(m.data); if (j.id && pending.has(j.id)) { pending.get(j.id)(j); pending.delete(j.id); } };
await new Promise((r) => (ws.onopen = r));
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send("Page.enable");
await send("Page.navigate", { url });
await new Promise((r) => setTimeout(r, 2500));
const pdf = await send("Page.printToPDF", { printBackground: true, preferCSSPageSize: true, marginTop: 0, marginBottom: 0, marginLeft: 0, marginRight: 0 });
if (!pdf.result) { console.error(pdf); process.exit(1); }
writeFileSync(out, Buffer.from(pdf.result.data, "base64"));
console.log("written", out);
ws.close(); process.exit(0);
