// Phase 0 lint gate (placeholder until ESLint config lands):
// 1) Ban direct Prisma client import outside the tenant-context helper
//    (checklist section 2: single tenant-context helper only).
// 2) Ban session-level SET (must be SET LOCAL, transaction-scoped).
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

const srcDir = new URL('../src', import.meta.url).pathname;
const problems = [];
function walk(dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p);
    else if (p.endsWith('.ts')) {
      const text = readFileSync(p, 'utf8');
      if (/@prisma\/client/.test(text) && !p.includes('tenant-context')) {
        problems.push(`${p}: direct @prisma/client import outside tenant-context helper`);
      }
      if (/\bSET\s+(?!LOCAL\b)/.test(text)) {
        problems.push(`${p}: session-level SET found; use SET LOCAL only`);
      }
    }
  }
}
walk(srcDir);
if (problems.length) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log('lint ok (phase-0 gate)');
