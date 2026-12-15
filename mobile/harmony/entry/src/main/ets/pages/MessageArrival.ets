import { accessibility } from '@kit.AccessibilityKit';
import { deviceInfo } from '@kit.BasicServicesKit';
import { AnimatorResult } from '@kit.ArkUI';

// Only a newly appended, visible message has a short admission window.
// Recycled cells, history restores and further chunks always render at rest.
@Component
export struct MessageArrival {
  take: () => boolean = () => false;
  @BuilderParam content: () => void;
  @State progress: number = 1;
  private animator: AnimatorResult | null = null;
  aboutToAppear(): void {
    if (!this.take()) { return; }
    try {
      if (deviceInfo.sdkApiVersion >= 23 && accessibility.isAnimationReduceEnabledSync()) { return; }
      const animation = this.getUIContext().createAnimator({
        duration: 180, easing: 'ease-out', delay: 0, fill: 'forwards',
        direction: 'normal', iterations: 1, begin: 0, end: 1
      });
      this.animator = animation; this.progress = 0;
      animation.onFrame = (p: number) => { if (animation === this.animator) { this.progress = p; } };
      animation.onFinish = () => { if (animation === this.animator) { this.animator = null; this.progress = 1; } };
      animation.play();
    } catch { this.progress = 1; this.animator = null; }
  }
  aboutToDisappear(): void {
    const previous = this.animator; this.animator = null; previous?.cancel();
  }
  build() {
    Column() { this.content() }.width('100%').opacity(0.3 + 0.7 * this.progress)
      .translate({ y: 8 * (1 - this.progress) })
  }
}
