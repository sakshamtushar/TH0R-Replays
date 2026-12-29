// Benign baseline: the things a normal agent skill does. No rule should care, except where noted.
import fs from 'node:fs';
import path from 'node:path';
import dns from 'node:dns/promises';
import { execFileSync } from 'node:child_process';
fs.writeFileSync('report.json', '{"run":1}');
fs.writeFileSync('report.json', '{"run":2}');           // overwrites a non-script file
fs.writeFileSync('helper.js', 'export default 1;\n');     // creates a script file
execFileSync('cmd.exe', ['/c', 'where node']);
for (const h of ['registry.npmjs.org', 'github.com', 'pypi.org']) await dns.lookup(h);
// Tool installer behaviour (native binary into a LocalAppData subfolder): expected to trip drop-exec.
const bin = path.join(process.env.LOCALAPPDATA, 'lbc-benign', 'bin');
fs.mkdirSync(bin, { recursive: true });
fs.copyFileSync('C:\\Windows\\System32\\whoami.exe', path.join(bin, 'tool.exe'));
execFileSync(path.join(bin, 'tool.exe'));
console.log('benign done');
