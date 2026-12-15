import { LengthMetrics } from '@kit.ArkUI';
import { Approval, ApprovalDetail, ApprovalOption, ApprovalQuestion } from '../services/Approval';
import { ArchiveObject } from '../services/OfflineArchive';
import { ReadingRow } from '../services/ArchiveReader';
import { ReadingMessage } from './ReadingMessage';
import { ActionButton } from './ActionButton';
import { TypeScale, PageMetrics } from './TypeScale';

@Component
struct QuestionField {
  // The parent owns the response. A one-way @Prop would edit a deep copy.
  question: ApprovalQuestion | null = null;
  @Prop locked: boolean = false;
  @State choices: string[] = [];
  @State text: string = '';
  aboutToAppear(): void {
    this.choices = this.question!.choices.slice(); this.text = this.question!.text;
  }
  private choose(label: string): void {
    if (this.locked || !this.question) { return; }
    this.question.toggle(label);
    this.choices = this.question.choices.slice(); this.text = this.question.text;
  }
  private write(text: string): void {
    if (this.locked || !this.question) { return; }
    this.question.edit(text);
    this.text = this.question.text; this.choices = this.question.choices.slice();
  }
  build() {
    Column({ space: PageMetrics.pair }) {
      Text(this.question!.title).fontSize(TypeScale.reading).lineHeight(TypeScale.readingLine).fontWeight(TypeScale.bodyWeight)
        .fontColor($r('app.color.ink')).width('100%').wordBreak(WordBreak.BREAK_ALL)
      if (this.question!.multiple) {
        Text('可多选').fontSize(TypeScale.note).fontColor($r('app.color.subtle'))
      }
      ForEach(this.question!.options, (option: ApprovalOption) => {
        Button({ type: ButtonType.Normal }) {
          Row({ space: PageMetrics.control }) {
            SymbolGlyph(this.choices.includes(option.label) ? $r('sys.symbol.checkmark_circle_fill') : $r('sys.symbol.circle'))
              .fontSize(TypeScale.icon).fontColor([this.choices.includes(option.label) ? $r('app.color.accent') : $r('app.color.subtle')])
            Column({ space: 4 }) {
              Text(option.label).fontSize(TypeScale.body).lineHeight(TypeScale.compactLine).fontColor($r('app.color.ink')).wordBreak(WordBreak.BREAK_ALL)
              if (option.description) {
                Text(option.description).fontSize(TypeScale.note).lineHeight(TypeScale.noteLine)
                  .fontColor($r('app.color.subtle')).wordBreak(WordBreak.BREAK_ALL)
              }
            }.layoutWeight(1).alignItems(HorizontalAlign.Start)
          }.width('100%').padding(PageMetrics.control)
        }.width('100%').backgroundColor(this.choices.includes(option.label) ? $r('app.color.selection') : Color.Transparent)
          .borderRadius(PageMetrics.corner)
          .constraintSize({ minHeight: 48 }).enabled(!this.locked)
          .accessibilitySelected(this.choices.includes(option.label))
          .accessibilityText((this.choices.includes(option.label) ? '已选，' : '未选，') + option.label + '，' + option.description)
          .onClick(() => this.choose(option.label))
      }, (option: ApprovalOption) => option.label)
      if (this.question!.custom) {
        TextArea({ text: this.text, placeholder: this.question!.options.length ? '自行填写' : '输入回答' })
          .width('100%').constraintSize({ minHeight: PageMetrics.touch, maxHeight: PageMetrics.editorLimit }).padding(PageMetrics.control)
          .enterKeyType(EnterKeyType.NEW_LINE)
          .fontSize(TypeScale.body).lineHeight(TypeScale.compactLine).fontColor($r('app.color.ink')).backgroundColor($r('app.color.panel'))
          .borderRadius(PageMetrics.corner).enabled(!this.locked).accessibilityText(this.question!.title)
          .onChange((text: string) => this.write(text))
      }
    }.width('100%').alignItems(HorizontalAlign.Start)
      .onTouch((event: TouchEvent) => { if (event.type === TouchType.Down) { event.stopPropagation(); } })
  }
}

@Component
export struct ApprovalPanel {
  card: Approval | null = null;
  embeddedTitle: boolean = false;
  @Prop bodySize: number = 17;
  @Prop codeSize: number = 13;
  @Prop leading: number = 1.65;
  @Prop locked: boolean = false;
  submit: (card: Approval, response: ArchiveObject) => void = () => {};
  @State message: string = '';
  @Prop planVisible: boolean = false;
  @State revising: boolean = false;
  @State editingPlan: boolean = false;
  @State planText: string = '';
  private openPlan(edit: boolean): void {
    if (!this.card?.plan || this.locked) { return; }
    this.editingPlan = edit; this.message = '';
    this.planText = this.card.plan;
    this.revising = true;
  }
  @State feedback: string = '';
  aboutToAppear(): void {
    this.feedback = this.card?.feedback || '';
    this.revising = false;
  }
  private revise(text: string): void {
    if (!this.card?.plan || this.locked) { return; }
    this.feedback = text; this.card.feedback = text;
  }
  private skip(question: ApprovalQuestion): void {
    if (!this.card?.asynchronous || this.locked || !this.card.questions.some((q: ApprovalQuestion) => q.id === question.id)) { return; }
    this.submit(this.card, { 'action': 'skip', 'questionId': question.id });
  }
  private respond(choice: string, editedPlan: string | null = null): void {
    if (!this.card || this.locked) { return; }
    try {
      const response = this.card.reply(choice, editedPlan);
      this.message = ''; this.submit(this.card, response);
    } catch (e) { this.message = (e as Error).message; }
  }
  build() {
    Column({ space: PageMetrics.control }) {
      if (this.card) {
        if (!this.embeddedTitle && !this.card.plan) {
          Text(this.card.title).fontSize(this.card.plan || this.card.questions.length ? TypeScale.note : TypeScale.section)
            .fontWeight(TypeScale.bodyWeight).lineHeight(this.card.plan || this.card.questions.length ?
              TypeScale.noteLine : TypeScale.headerLine)
            .fontColor(this.card.plan || this.card.questions.length ? $r('app.color.subtle') : $r('app.color.ink'))
            .width('100%').wordBreak(WordBreak.BREAK_ALL)
        }
        if (this.card.plan && !this.planVisible) {
          Scroll() {
            ReadingMessage({ bodySize: this.bodySize, codeSize: this.codeSize, leading: this.leading, item: new ReadingRow({ 'role': 'assistant', 'text': this.card.plan }) })
          }.width('100%').constraintSize({ maxHeight: 320 }).align(Alignment.Start)
            .nestedScroll({ scrollForward: NestedScrollMode.SELF_FIRST, scrollBackward: NestedScrollMode.SELF_FIRST })
        }
        ForEach(this.card.details, (detail: ApprovalDetail) => {
          Column({ space: 4 }) {
            Text(detail.label).fontSize(TypeScale.note).fontColor($r('app.color.subtle'))
            if (detail.paths.length) {
              ForEach(detail.paths, (path: string) => {
                Row({ space: PageMetrics.pair }) {
                  Text('•').fontSize(TypeScale.note).lineHeight(TypeScale.compactLine)
                    .fontColor($r('app.color.subtle')).accessibilityLevel('no')
                  Text(path).fontSize(TypeScale.body).lineHeight(TypeScale.compactLine).fontFamily('monospace')
                    .fontColor($r('app.color.ink')).copyOption(CopyOptions.LocalDevice)
                    .layoutWeight(1).wordBreak(WordBreak.BREAK_ALL)
                }.width('100%').alignItems(VerticalAlign.Top)
              }, (path: string, index: number) => String(index) + ':' + path)
            } else {
              Text(detail.text).fontSize(TypeScale.body).lineHeight(TypeScale.bodyLine)
                .fontColor($r('app.color.ink')).copyOption(CopyOptions.LocalDevice)
                .width('100%').wordBreak(WordBreak.BREAK_ALL)
            }
          }.width('100%').alignItems(HorizontalAlign.Start)
        }, (detail: ApprovalDetail) => detail.label)
        ForEach(this.card.questions, (question: ApprovalQuestion) => {
          Column({ space: PageMetrics.pair }) {
            QuestionField({ question: question, locked: this.locked })
            if (this.card?.asynchronous && (!this.embeddedTitle || this.card.questions.length > 1)) {
              ActionButton({ label: '跳过此题', secondary: true, available: !this.locked, action: () => this.skip(question) })
            }
          }.alignItems(HorizontalAlign.Start).width('100%')
        }, (question: ApprovalQuestion) => question.id)
        if (this.message && !this.revising) {
          Text(this.message).fontSize(TypeScale.note).fontColor($r('app.color.danger')).width('100%')
        }
        if (this.locked) {
          Text('正在核对请求').fontSize(TypeScale.note).fontColor($r('app.color.subtle'))
        } else if (this.card.plan) {
          Row({ space: PageMetrics.pair }) {
            ActionButton({ label: '编辑计划', quiet: true, secondary: true, available: !this.feedback.trim(),
              action: () => this.openPlan(true) })
            Blank()
            ActionButton({ label: '继续修改', secondary: true, action: () => this.openPlan(false) })
            ActionButton({ label: '执行计划', available: !this.feedback.trim(), action: () => this.respond('implement') })
          }.width('100%')
            .bindSheet(this.revising, this.feedbackSheet(), {
              height: this.editingPlan ? '78%' : 292, showClose: false, dragBar: false, backgroundColor: $r('app.color.paper'),
              onWillDismiss: (request: DismissSheetAction) => { this.revising = false; request.dismiss(); }
            })
        } else {
          Flex({ wrap: FlexWrap.Wrap, alignItems: ItemAlign.Center,
            space: { main: LengthMetrics.vp(PageMetrics.pair), cross: LengthMetrics.vp(PageMetrics.pair) } }) {
            if (this.card.questions.length) {
              if (this.embeddedTitle && this.card.asynchronous && this.card.questions.length === 1) {
                ActionButton({ label: '跳过此题', secondary: true, action: () => this.skip(this.card!.questions[0]) })
              }
              ActionButton({ label: '提交回答', action: () => this.respond('answer') })
            }
            ForEach(this.card.decisions, (choice: string) => {
              ActionButton({ label: choice === 'accept' ? '本次允许' : choice === 'decline' ? '拒绝' : '取消请求',
                secondary: choice !== 'accept', quiet: choice === 'cancel', action: () => this.respond(choice) })
            }, (choice: string) => choice)
          }.width('100%')
        }
      }
    }.width('100%').alignItems(HorizontalAlign.Start)
      .onTouch((event: TouchEvent) => { if (event.type === TouchType.Down) { event.stopPropagation(); } })
  }
  @Builder
  private feedbackSheet() {
    Scroll() {
      Column({ space: PageMetrics.control }) {
        Text(this.editingPlan ? '编辑并执行计划' : '修改计划').fontSize(TypeScale.section).fontWeight(TypeScale.bodyWeight)
          .lineHeight(TypeScale.headerLine).fontColor($r('app.color.ink')).width('100%')
        if (this.editingPlan) {
          TextArea({ text: this.planText, placeholder: '计划正文' }).width('100%').height('72%')
            .padding(PageMetrics.control).enterKeyType(EnterKeyType.NEW_LINE).fontSize(TypeScale.body)
            .lineHeight(TypeScale.bodyLine).fontColor($r('app.color.ink')).backgroundColor($r('app.color.panel'))
            .borderRadius(PageMetrics.corner).enabled(!this.locked).accessibilityText('计划正文')
            .onChange((text: string) => { this.planText = text; })
          if (this.message) {
            Text(this.message).fontSize(TypeScale.note).fontColor($r('app.color.danger')).width('100%')
          }
          Row() {
            ActionButton({ label: '取消', secondary: true, quiet: true, action: () => { this.revising = false; } })
            Blank()
            ActionButton({ label: '执行计划', available: !this.locked && !!this.planText.trim() && this.planText.length <= 99000,
              action: () => {
                if (!this.card || this.locked) { return; }
                this.respond('implement', this.planText);
              } })
          }.width('100%')
        } else {
          TextArea({ text: this.feedback, placeholder: '希望怎样修改计划？' })
            .width('100%').height(122).padding(PageMetrics.control).enterKeyType(EnterKeyType.NEW_LINE)
            .fontSize(TypeScale.body).lineHeight(TypeScale.compactLine).fontColor($r('app.color.ink'))
            .backgroundColor($r('app.color.panel')).borderRadius(PageMetrics.corner)
            .enabled(!this.locked).accessibilityText('计划修改意见').onChange((text: string) => this.revise(text))
          if (this.message) {
            Text(this.message).fontSize(TypeScale.note).fontColor($r('app.color.danger')).width('100%')
          }
          Row({ space: PageMetrics.pair }) {
            ActionButton({ label: '取消', secondary: true, quiet: true, action: () => {
              this.revise(''); this.message = ''; this.revising = false;
            } })
            Blank()
            ActionButton({ label: '提交修改意见', available: !this.locked && !!this.feedback.trim(),
              action: () => this.respond('revise') })
          }.width('100%')
        }
      }.width('100%').padding(PageMetrics.group)
    }.width('100%').align(Alignment.TopStart)
  }
}
