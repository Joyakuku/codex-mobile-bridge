"""Add a read-only, pinned, synthetic two-answer comparison to an unsigned archive."""
from pathlib import Path
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
if root == (here.parents[2]/'mobile/harmony').resolve() or not (root/'tsnet/main.go').is_file():
    raise SystemExit('use a fresh disposable archive')
pin = sys.stdin.readline().strip()
if not re.fullmatch('[a-f0-9]{64}', pin):
    raise SystemExit('need an independent test scope fingerprint on stdin')
ets = root/'entry/src/main/ets'
page = ets/'pages/WorkspacePage.ets'
reader = ets/'services/OnlineReader.ets'
http = ets/'services/GatewayHttp.ets'
lab = ets/'services/NetworkLab.ets'
if any(p.resolve() != p for p in [page, reader, http, lab, root/'tsnet/main.go', root/'entry/src/main/cpp/private_net.h']):
    raise SystemExit('linked source')
subprocess.run([sys.executable, '-B', str(here/'stage.py'), str(root)], check=True)


def patch(file, old, new):
    src = file.read_text()
    if src.count(old) != 1:
        raise ValueError('unexpected layout in '+file.name)
    file.write_text(src.replace(old, new))


patch(page, 'const result = await this.online.projectReader().measureLink(test, index, this.baseline);',
      """const selected = this.selection, origin = this.proof;
      if (!origin || !selected || origin.verifiedSession !== selected) { throw new Error('closed'); }
      const result = await this.online.projectReader().measureLink(test, index, this.baseline, origin,
        () => this.lab === test && this.foreground && this.settings && this.section === '本次运行耗时' &&
          this.selection === selected && this.proof === origin && !origin.denied);""")
patch(reader, '  async measureLink(lab: NetworkLab, index: number, baseline: number): Promise<string> {',
      (here/'SessionRead.ets.in').read_text().replace('__PIN__', pin)+
      '''  async measureLink(lab: NetworkLab, index: number, baseline: number, origin: ReaderSnapshot,
    scope: () => boolean): Promise<string> {
    await this.measureSession(lab, origin, scope);''')
patch(reader, '    return lab.run(this.base, cookie, csrf, current, index, baseline);',
      '    return lab.run(this.base, cookie, csrf, () => scope() && current(), index, baseline);')
patch(reader, 'const projection = memberOnly && target.provider', 'const projection = (this.http.testSession ? (memberOnly && this.labProjection) : memberOnly) && target.provider')
patch(http, '  private timeout: number;', '''  testSession: string = '';
  testList: string = '';
  testPort: string = '';
  testCalls: number = 0;
  testAuth: number = 0;
  testCatalog: number = 0;
  testRecent: number = 0;
  testKnown: number = 0;
  testProjected: number = 0;
  testHandshake: number = 0;
  testLast: number = 0;
  private timeout: number;''')
patch(http, '    const proxy = PrivateNetwork.endpoint(base);', r'''    const normal = PrivateNetwork.endpoint(base);
    const checking = !!this.testSession;
    if (checking) {
      const allowed = path === '/api/auth' || path === this.testList || path === this.testList + '&member=' + this.testSession ||
        (path.startsWith('/api/sessions/' + this.testSession + '/sync?host=local&mode=recent&limit=40') &&
         /^([&]known=(?:[0-9a-f]{24}-(?:[0-9]+|error)|process-[0-9a-f]{24}):[a-f0-9]{24})*$/.test(path.slice(path.indexOf('&limit=40') + 9)));
      if (!allowed || !cookie || body !== undefined || consume || Object.keys(extra).length ||
          (this.testPort && !/^http:\/\/127\.0\.0\.1:[0-9]{4,5}$/.test(this.testPort))) { throw new Error('closed'); }
      this.testCalls++;
    }
    const proxy = checking && this.testPort ? this.testPort : normal;''')
patch(http,'collectTimeInfo: detail,','collectTimeInfo: detail || checking,')
patch(http,'      status = response.statusCode;', '''      status = response.statusCode;
      if (checking) {
        this.testLast = status;
        if (path === '/api/auth') { this.testAuth += bytes; }
        else if (path.startsWith('/api/sessions?')) {
          this.testCatalog += bytes;
          if (path.includes('&member=')) { this.testProjected++; }
        } else {
          this.testRecent += bytes;
          if (path.includes('&known=')) { this.testKnown++; }
        }
        if (!response.timeInfo) { this.testHandshake = -1; }
        else if (this.testHandshake >= 0 && response.timeInfo.tlsHandshakeTimeMs > 0) { this.testHandshake++; }
      }''')
patch(lab,'  private alive:',(here/'SessionLink.ets.in').read_text()+'  private alive:')
patch(lab,'this.alive = false; this.close();','this.alive = false; this.cancelRead?.(); this.read = null; this.close();')
code = lab.read_text()
start = code.index("      const first = await this.sample('cold');")
end = code.index("      if (this.port) { this.lines.push('dials,", start)
patch(lab, code[start:end], """      if (await this.sample('cold') < 0) { throw new Error('closed'); }
      for (let i = 0; i < 12; i++) {
        if (!this.alive || !current() || await this.sample('warm') < 0) { throw new Error('closed'); }
      }
      this.close();
      await this.sessionPairs(index);
""")
# This mode never uploads or fetches a bulk calibration asset.
code = lab.read_text()
patch(lab, code[code.index("    const upload ="):code.index("    const start = this.now();")],
      """    const path = '/mobile-channel';
    const request = new rcp.Request(this.base + path, 'GET', {
      'User-Agent': MobileIdentity.userAgent(), 'Origin': this.base, 'Accept-Encoding': 'identity',
      'Cache-Control': 'no-store' });
""")
patch(lab, ' || (large && bytes !== 491666)', '')
