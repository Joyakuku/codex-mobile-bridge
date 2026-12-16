"""Run the production reader + page after two missing tail chunks, offline."""
from pathlib import Path
import json
import runpy

here = Path(__file__).resolve().parent
sample = runpy.run_path(str(here / 'body.py'))['fixture'](65537)
assert list(sample['frames']) == ['0', '65536']
lab = runpy.run_path(str(here / 'send.py'))
replace, splice, page, service = (lab[key] for key in ('replace', 'splice', 'page', 'service'))
index = page / 'Index.ets'
replace(index, index.read_text(), (here / 'QuietPage.ets.in').read_text())
with (service / 'StartupProbe.ets').open('x') as out:
    out.write((here / 'StartupProbe.ets.in').read_text())
probe = service / 'SendProbe.ets'
replace(probe, 'export class SendProbe {', '''interface QuietData {
  page: ArchiveObject;
  frames: Record<string, ArchiveObject>;
  digest: string;
}

export class SendProbe {
  static data: QuietData = JSON.parse(%s) as QuietData;
  static first: number = 0;
  static tails: number = 0;
  static failures: number = 2;
  static invalid: number = 0;
''' % json.dumps(json.dumps(sample, ensure_ascii=False, separators=(',', ':')), ensure_ascii=False))
splice(probe, '    if (body !== undefined) {\n      const payload', "    if (path === '/api/auth')",
       "    if (body !== undefined) { SendProbe.invalid++; throw new Error('closed'); }\n")
splice(probe, "      const rows: ArchiveObject[]", "    if (active && path.startsWith(prefix+", """      const rows = SendProbe.data.page['rows'] as ArchiveObject[];
      return { 'version':'page', 'sourceVersion':'f'.repeat(24), 'meta':meta, 'index':rows,
        'rows':rows, 'bodyWindow':65536, 'hasMore':false } as ArchiveObject;
    }
    if (path.startsWith(prefix+'sync?') && path.includes('mode=body&')) {
      const offset = path.split('&offset=')[1].split('&')[0];
      const data = SendProbe.data.frames[offset];
      if (!data || !path.includes('&wide=1') || !path.includes('&key='+data['key']+'&version='+data['version']+'&')) {
        SendProbe.invalid++; throw new Error('bad chunk');
      }
      if (offset === '0') { SendProbe.first++; }
      else if (++SendProbe.tails <= SendProbe.failures) { throw new Error('gateway 502'); }
      return data;
    }
""")
msg = page / 'ReadingMessage.ets'
replace(msg, 'import { reducedMotion }', "import { StartupProbe } from '../services/StartupProbe';\nimport { reducedMotion }")
replace(msg, '.fontSize(this.headingSize(block)).lineHeight(this.proseLine(block))',
        """.fontSize(this.headingSize(block)).lineHeight(this.proseLine(block))
      .onVisibleAreaChange([0.0], (visible: boolean, ratio: number) => {
        if (visible && ratio > 0 && block.text === 'LABTAIL🚩') { StartupProbe.seen(this.getUIContext()); }
      })""")
assert 'offline-archive.db' not in (service / 'ArchiveDatabase.ets').read_text()
assert 'WorkspacePage' not in index.read_text()
