import { TypeScale, PageMetrics } from './TypeScale';

class DocumentPart {
  text: string;
  highlight: boolean;
  constructor(text: string, highlight: boolean) { this.text = text; this.highlight = highlight; }
}

// Plain text only, including HTML. Keep the selected line in its own block
// and cap the amount of text measured in any one ArkUI paragraph.
export class DocumentLines {
  parts: DocumentPart[] = [];
  start: number = 0;
  note: string = '';
  constructor(text: string, line: number) {
    if (!text) { this.note = '空文件'; return; }
    let first = 0, n = 1, chunk = '';
    while (first < text.length) {
      const index = text.indexOf('\n', first);
      const end = index < 0 ? text.length : index + 1;
      const selected = n === line;
      if (chunk && (selected || chunk.length + end - first > 2048)) {
        this.parts.push(new DocumentPart(chunk.replace(/\r?\n$/, ''), false)); chunk = '';
      }
      if (selected) { this.start = this.parts.length; }
      while (end - first > 2048) {
        const stop = first + (/[\ud800-\udbff]/.test(text[first + 2047]) ? 2047 : 2048);
        this.parts.push(new DocumentPart(text.slice(first, stop), selected)); first = stop;
      }
      chunk += text.slice(first, end); first = end;
      if (selected || first === text.length) {
        this.parts.push(new DocumentPart(chunk.replace(/\r?\n$/, ''), selected)); chunk = '';
      }
      n++;
    }
    if (line) { this.note = line < n ? '第 ' + line + ' 行' : '文件中已没有第 ' + line + ' 行'; }
  }
}

@Component
export struct ReadingDocument {
  content: DocumentLines = new DocumentLines('', 0);
  @Prop codeSize: number = 15;
  build() {
    Column({ space: PageMetrics.pair }) {
      if (this.content.note) {
        Text(this.content.note).fontSize(TypeScale.note).fontColor($r('app.color.subtle'))
          .padding({ left: PageMetrics.group, right: PageMetrics.group })
      }
      List({ initialIndex: this.content.start }) {
        ForEach(this.content.parts, (part: DocumentPart) => {
          ListItem() {
            Text(part.text || ' ').width('100%').fontFamily('monospace').fontSize(this.codeSize)
              .lineHeight(String(this.codeSize * 1.55) + 'fp').fontColor($r('app.color.ink'))
              .wordBreak(WordBreak.BREAK_ALL).copyOption(CopyOptions.LocalDevice)
              .backgroundColor(part.highlight ? $r('app.color.search_match') : Color.Transparent)
          }
        }, (_part: DocumentPart, i: number) => String(i))
      }.width('100%').layoutWeight(1).padding({ left: PageMetrics.group, right: PageMetrics.group })
    }.width('100%').height('100%').alignItems(HorizontalAlign.Start)
  }
}
