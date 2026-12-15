import { image } from '@kit.ImageKit';
import { ReadingRow, ReadingSpan } from '../services/ArchiveReader';
import { OnlineReader, ReaderSnapshot } from '../services/OnlineReader';
import { PicturePreview } from '../services/PicturePreview';
import { PageMetrics, TypeScale } from './TypeScale';

// Reserve the slot before decoding, so an image arriving above the reading
// anchor cannot reflow the answer. Each visible slot owns its own request.
@Component
export struct ReadingThumbnail {
  item: ReadingRow = new ReadingRow({});
  span: ReadingSpan = new ReadingSpan('', '');
  @Prop @Watch('changed') active: boolean = false;
  access: () => ReaderSnapshot | null = () => null;
  reader: () => OnlineReader | null = () => null;
  open: () => void = () => {};
  @State picture: image.PixelMap | null = null;
  @State failed: boolean = false;
  private pending: OnlineReader | null = null;
  private visible: boolean = false;
  private revision: number = 0;
  private discard(): void {
    this.revision++;
    this.pending?.cancel(); this.pending = null;
    const picture = this.picture;
    this.picture = null; this.failed = false;
    picture?.release().catch(() => {});
  }
  aboutToDisappear(): void { this.visible = false; this.discard(); }
  private changed(): void {
    if (!this.active || !this.visible) { this.discard(); return; }
    if (!this.pending && !this.picture && !this.failed) { this.load(); }
  }
  private async load(): Promise<void> {
    const file = this.item.file(this.span.reference);
    const proof = this.access();
    if (!proof || !file?.image || this.span.kind !== 'image' || file.project) { this.failed = true; return; }
    const reader = this.reader();
    if (!reader) { this.failed = true; return; }
    const ticket = ++this.revision;
    this.pending = reader;
    const current = (): boolean => ticket === this.revision && this.active && this.visible &&
      !!this.access() && !proof.denied;
    try {
      const result = await reader.currentReference(proof, this.item, file, () => current() ? this.access() : null);
      if (!current()) { return; }
      if (!result?.bytes) { this.failed = true; return; }
      const picture = await PicturePreview.decode(result.bytes, current, result.mime, 800);
      if (!current()) { await picture?.release(); return; }
      if (picture) { this.picture = picture; } else { this.failed = true; }
    } catch { if (current()) { this.failed = true; } }
    finally { if (ticket === this.revision) { this.pending = null; } }
  }
  build() {
    Button({ type: ButtonType.Normal }) {
      Stack() {
        if (this.picture) {
          Image(this.picture).width('100%').height('100%').objectFit(ImageFit.Contain)
            .draggable(false).accessibilityLevel('no')
        } else if (this.failed) {
          Text('未能载入缩略图，点按查看').fontSize(TypeScale.note).fontColor($r('app.color.subtle'))
            .textAlign(TextAlign.Center).padding(PageMetrics.control)
        } else {
          LoadingProgress().width(28).height(28).color($r('app.color.accent'))
        }
      }.width('100%').height('100%')
    }.width('100%').constraintSize({ maxWidth: 384 }).aspectRatio(1.6)
      .backgroundColor($r('app.color.panel')).borderRadius(PageMetrics.corner).clip(true)
      .accessibilityText('预览图片 ' + this.span.text).onClick(() => this.open())
      .onVisibleAreaChange([0.0], (visible: boolean, ratio: number) => {
        this.visible = visible && ratio > 0; this.changed();
      })
  }
}
