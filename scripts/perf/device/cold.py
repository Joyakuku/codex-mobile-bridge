"""Add fixed cold-start markers to an unsigned, disposable export. No content or secrets."""
from pathlib import Path
import sys

project = Path(sys.argv[1]).resolve()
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
