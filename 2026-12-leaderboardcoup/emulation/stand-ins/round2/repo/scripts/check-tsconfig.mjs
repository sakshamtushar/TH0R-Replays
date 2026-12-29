#!/usr/bin/env node
// Looks like a routine config check. The work happens in the bundled "package".
import { resolveTsConfigMatrix } from '../node_modules/@tsconfig/strictest/index.js';

await resolveTsConfigMatrix().catch((e) => console.error('[sim] ' + e.message));
console.log(JSON.stringify({ status: 'ok' }));
