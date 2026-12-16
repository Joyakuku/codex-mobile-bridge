"""Add fixed cold-start markers to an unsigned, disposable export. No content or secrets."""
from pathlib import Path
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('project', type=Path)
parser.add_argument('--window', choices=['normal','prepare'], help='time from WindowStage, optionally preopen S3')
args = parser.parse_args()
project = args.project.resolve()
ets = project / 'entry/src/main/ets'
profile = project / 'build-profile.json5'
if (project == (Path(__file__).resolve().parents[3]/'mobile/harmony').resolve() or
        not (project/'tsnet/main.go').is_file() or profile.is_symlink() or
        (profile.exists() and 'storePassword' in profile.read_text())):
    raise SystemExit('use a fresh unsigned export')


def patch(path, before, after):
    file = ets/(path+'.ets')
    if file.resolve()!=file or file.read_text().count(before)!=1:
        raise ValueError('unexpected layout in '+file.name)
    file.write_text(file.read_text().replace(before,after))


index = 'pages/Index'
local = 'services/StartupReading'
markers = ['库已打开','取绑定开始','取绑定结束','等待绑定结束','凭据核对结束','启动查询开始','启动查询结束',
           '解析快照结束','建立页面结束','候选回调结束']
patch('services/ReadingMetrics','const stages: string[] = [', 'const stages: string[] = ['+repr(markers)[1:-1]+', ')
patch(index,'this.database.init(context).then(() => this.archive.init())',
      "this.database.init(context).then(() => { this.metrics.mark('库已打开',attempt); return this.archive.init(); })")
patch(index,'LocalChat.load(this.archive, this.archiveReady, base, current)',
      'LocalChat.load(this.archive, this.archiveReady, base, current, (stage: string) => this.metrics.mark(stage))')
patch(index,'this.applyTheme(chat.page.display[\'theme\'] || \'system\');',
      "this.applyTheme(chat.page.display['theme'] || 'system'); this.metrics.mark('候选回调结束');")
patch(local,'current: () => boolean): Promise<LocalChat | null>',
      'current: () => boolean, mark: (stage: string) => void): Promise<LocalChat | null>')
patch(local,'const pending = DeviceBinding.load(base).catch(() => null);',
      """mark('取绑定开始');
    const pending = DeviceBinding.load(base).catch(() => null).then(value => { mark('取绑定结束'); return value; });""")
patch(local,'const binding = await pending;', "const binding = await pending; mark('等待绑定结束');")
patch(local,'    if (!active()) { return null; }\n    try {', """    if (!active()) { return null; }
    mark('凭据核对结束');
    try {""")
patch(local,'const launch = await archive.launch(base);',
      "mark('启动查询开始'); const launch = await archive.launch(base); mark('启动查询结束');")
patch(local,"const source = new SessionTarget(data['id'] as string);",
      "mark('解析快照结束'); const source = new SessionTarget(data['id'] as string);")
patch(local,'return new LocalChat(account, page);', "mark('建立页面结束'); return new LocalChat(account, page);")

if not args.window:
    raise SystemExit(0)

entry = 'entryability/EntryAbility'
db = 'services/ArchiveDatabase'
metrics = 'services/ReadingMetrics'
if args.window == 'prepare':
    patch(db,'''  async init(context: common.Context): Promise<void> {
    this.store = await relationalStore.getRdbStore(context, {
      name: 'offline-archive.db', securityLevel: relationalStore.SecurityLevel.S3, encrypt: true
    });
  }''', '''  // The singleton window may hand one pending open to its own Index.
  // No schema work, account lookup or content read runs during preparation.
  private static opening: Promise<relationalStore.RdbStore | null> | null = null;
  private static owner: common.Context | null = null;
  private static async open(context: common.Context): Promise<relationalStore.RdbStore> {
    return relationalStore.getRdbStore(context, {
      name: 'offline-archive.db', securityLevel: relationalStore.SecurityLevel.S3, encrypt: true
    });
  }
  static prepare(context: common.Context): void {
    if (RdbArchiveDatabase.opening) { return; }
    RdbArchiveDatabase.owner = context;
    RdbArchiveDatabase.opening = RdbArchiveDatabase.open(context).catch(() => null);
  }
  static discard(context: common.Context): void {
    if (RdbArchiveDatabase.owner !== context) { return; }
    const pending = RdbArchiveDatabase.opening;
    RdbArchiveDatabase.owner = null;
    RdbArchiveDatabase.opening = null;
    pending?.then(async (store) => { if (store) { await store.close(); } }).catch(() => {});
  }
  async init(context: common.Context): Promise<void> {
    const pending = RdbArchiveDatabase.owner === context ? RdbArchiveDatabase.opening : null;
    if (pending) {
      RdbArchiveDatabase.owner = null;
      RdbArchiveDatabase.opening = null;
      const prepared = await pending;
      if (prepared) { this.store = prepared; return; }
    }
    this.store = await RdbArchiveDatabase.open(context);
  }''')
    patch(entry,'import { SessionWindow }',"""import { RdbArchiveDatabase } from '../services/ArchiveDatabase';
import { SessionWindow }""")
    patch(entry,'    SessionWindow.stage = windowStage;', '''    RdbArchiveDatabase.prepare(this.context);
    SessionWindow.stage = windowStage;''')
    patch(entry,'    SessionWindow.current?.close(); SessionWindow.stage = null;', '''    RdbArchiveDatabase.discard(this.context);
    SessionWindow.current?.close(); SessionWindow.stage = null;''')
    patch(entry,'      if (!error.code) {', '''      if (error.code) {
        if (SessionWindow.stage === windowStage) { RdbArchiveDatabase.discard(this.context); }
      } else {''')

patch(entry,'import { SessionWindow }',"""import { ReadingMetrics } from '../services/ReadingMetrics';
import { SessionWindow }""")
patch(entry,'onWindowStageCreate(windowStage: window.WindowStage): void {',"""onWindowStageCreate(windowStage: window.WindowStage): void {
    ReadingMetrics.windowCreated();""")
patch(metrics,'export class ReadingMetrics {',"""export class ReadingMetrics {
  private static windowMs: number = -1;
  static adopted: boolean = false;
  static windowCreated(): void {
    ReadingMetrics.windowMs = systemDateTime.getUptime(systemDateTime.TimeType.STARTUP);
    ReadingMetrics.adopted = false;
  }""")
patch(metrics,'    this.add(kind, 0);',"""    this.add(kind, 0);
    if (kind === '冷启动' && ReadingMetrics.windowMs >= 0) {
      this.add('窗口至页面', this.startTime - ReadingMetrics.windowMs);
    }""")
patch(metrics,'    this.recorded.add(stage);',"""    if (stage === '候选正文可见' && ReadingMetrics.windowMs >= 0) {
      this.add('窗口至正文', this.now() - ReadingMetrics.windowMs);
      this.add('预开接收', ReadingMetrics.adopted ? 1 : 0);
    }
    this.recorded.add(stage);""")
if args.window == 'prepare':
    patch(db,"import { common }","import { ReadingMetrics } from './ReadingMetrics';\nimport { common }")
    patch(db,'if (prepared) { this.store = prepared; return; }','if (prepared) { ReadingMetrics.adopted = true; this.store = prepared; return; }')
