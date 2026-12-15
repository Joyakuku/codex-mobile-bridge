import { DocumentGuard } from './DocumentGuard';
import { OfflineShell } from './OfflineShell';

// A local main document is never a gateway. Only the packaged reader may
// call the offline controller, and only while its exact document is active.
export class OfflineDocument extends DocumentGuard {
  navigate(base: string): number {
    if (base !== OfflineShell.ORIGIN) { throw new Error('离线页面来源无效'); }
    return this.replace(base);
  }
  accepts(url: string, current: string, generation: number = this.generation): boolean {
    return this.foreground && generation === this.generation && this.base === OfflineShell.ORIGIN &&
      OfflineShell.reader(url) && OfflineShell.reader(current);
  }
}
