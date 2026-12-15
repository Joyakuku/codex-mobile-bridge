import { PrivateNetwork } from './PrivateNetwork';
import { rcp } from '@kit.RemoteCommunicationKit';
import { util } from '@kit.ArkTS';
import { GatewayUrl } from './GatewayUrl';
import { MobileIdentity } from './MobileIdentity';

export interface GatewayResponse {
  status: number;
  headers: rcp.ResponseHeaders;
  data: Uint8Array;
}

/** Private native requests never inherit redirects, a page's fetch, or its JS auth claims. */
export class GatewayHttp {
  private sessions: Set<rcp.Session> = new Set();
  private timeout: number;
  constructor(timeout: number = 45000) { this.timeout = timeout; }

  private close(session: rcp.Session): void { if (this.sessions.delete(session)) { session.close(); } }
  cancel(): void { for (const session of this.sessions) { this.close(session); } }

  private projectBlock(path: string, size: number): boolean {
    const prefix = /^\/api\/(?:sessions\/[a-f0-9-]{36}\/workspace\/upload\?host=[^&#?]+|desktop-sessions\/(?:claude|deepseek|zcode|antigravity)\/workspace\/upload\?sessionId=[^&#?]+(?:&entry=[^&#?]+)?)&path=[^&#?]+&uploadId=[a-f0-9-]{36}&uploadAction=(start|append|finish|cancel)&total=(\d{1,13})&offset=(\d{1,13})&digest=[a-f0-9]{64}$/;
    const match = prefix.exec(path);
    if (!match || /[\r\n]/.test(path)) { return false; }
    const total = Number(match[2]), offset = Number(match[3]);
    if (total > 1099511627776 || offset > total) { return false; }
    if (match[1] === 'append') {
      return offset % 1048576 === 0 && size > 0 && size === Math.min(1048576, total - offset);
    }
    return size === 0 && offset === (match[1] === 'finish' ? total : 0);
  }

  async request(base: string, path: string, cookie: string, limit: number,
    consume?: (data: ArrayBuffer) => void, body?: string | ArrayBuffer, extra: Record<string, string> = {}): Promise<GatewayResponse> {
    if (GatewayUrl.origin(base) !== base || !path.startsWith('/api/') ||
      /[%\\]|(?:^|\/)\.{1,2}(?:\/|$)/.test(path.split('?')[0]) || /[\r\n]/.test(cookie)) {
      throw new Error('无效网关请求');
    }
    const binary = body !== undefined && typeof body !== 'string';
    if (binary) {
      const draft = /^\/api\/sessions\/[a-f0-9-]{36}\/draft-upload\?/.test(path) &&
        body.byteLength >= 1 && body.byteLength <= 20971520;
      if (!extra['X-CSRF-Token'] || (!draft && !this.projectBlock(path, body.byteLength))) {
        throw new Error('请核对附件请求');
      }
    }
    const chunks: Uint8Array[] = []; let bytes = 0, overflow = false, failed = false;
    let client: rcp.Session | undefined = undefined;
    client = rcp.createSession({ requestConfiguration: {
      proxy: { url: PrivateNetwork.endpoint(base), createTunnel: 'always' },
      transfer: { autoRedirect: false, timeout: { connectMs: Math.min(15000, this.timeout), transferMs: this.timeout } },
      tracing: { httpEventsHandler: { onDataReceive: (data: ArrayBuffer): number => {
        bytes += data.byteLength;
        if (bytes > limit) { overflow = true; if (client) { this.close(client); } return 0; }
        try { if (consume) { consume(data); } else { chunks.push(new Uint8Array(data)); } }
        catch { failed = true; if (client) { this.close(client); } return 0; }
        return data.byteLength;
      } } }
    } });
    const session = client; this.sessions.add(session);
    try {
      const headers: Record<string, string> = {
        'Origin': GatewayUrl.httpOrigin(base), 'User-Agent': MobileIdentity.userAgent(),
        'Content-Type': binary ? 'application/octet-stream' : 'application/json', 'Cache-Control': 'no-store', 'Accept-Encoding': 'identity'
      };
      headers['Cookie'] = cookie;
      for (const key of Object.keys(extra)) {
        const artifact = body === undefined && !consume && extra['X-Bridge-Preview'] === 'revalidate' &&
          /^\/api\/sessions\/[a-f0-9-]{36}\/files\/[a-f0-9]{64}\?/.test(path) &&
          (key === 'X-Bridge-Preview' || (key === 'If-None-Match' && /^"sha256-[a-f0-9]{64}"$/.test(extra[key])));
        const preview = key === 'If-None-Match' && body === undefined && !consume &&
          /^"[a-f0-9]{64}"$/.test(extra[key]) &&
          /^\/api\/sessions\/[a-f0-9-]{36}\/(?:desktop-images\/[a-f0-9]{64}|uploads\/[a-f0-9-]{36}\/preview)\?/.test(path);
        if ((!artifact && !preview && !['Range', 'If-Range', 'X-CSRF-Token'].includes(key)) || /[\r\n]/.test(extra[key])) { throw new Error('无效请求头'); }
        headers[key] = extra[key];
      }
      const request = new rcp.Request(base + path, body === undefined ? 'GET' : 'POST', headers);
      if (body !== undefined) { request.content = body; }
      const response = await session.fetch(request);
      if (overflow || failed) { throw new Error('无法安全接收网关响应'); }
      // Fail closed even if the platform ever ignores the redirect option.
      if (response.effectiveUrl && response.effectiveUrl.toString() !== base + path) {
        throw new Error('网关地址发生跳转');
      }
      const joined = new Uint8Array(consume ? 0 : bytes); let offset = 0;
      if (!consume) { for (const part of chunks) { joined.set(part, offset); offset += part.length; } }
      return { status: response.statusCode, headers: response.headers, data: joined };
    } finally { this.close(session); }
  }

  async json(base: string, path: string, cookie: string, body?: string, extra: Record<string, string> = {}): Promise<Object> {
    const response = await this.request(base, path, cookie, 2 * 1024 * 1024, undefined, body, extra);
    if (response.status !== 200) { throw new Error('网关请求失败 ' + response.status); }
    return JSON.parse(util.TextDecoder.create('utf-8', { ignoreBOM: true }).decodeToString(response.data)) as Object;
  }
}
