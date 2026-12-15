"""Read one bounded Harmony detailed network journal on stdin. Never echo unknown fields."""
from collections import defaultdict
import json
import re
import sys

TOKEN = r'[a-f0-9]{16}'
NUMBER = r'[0-9]{1,16}'
ROUTES = ('recent|body|older|range|process|watch|auth|sessions|list|side-chat|delivery|send|'
          'message-management|updates|upload|download|preview|draft-upload|reply-request|interrupt-turn|asset|other')
STAGES = ('begin|feedback|saved|verify|verified|claimed|dispatch|receipt|settled|unknown|blocked|'
          'waiting|review|confirmed|submitted|preview|ready|closed|textHit|subscribeStart|firstBytes')
EVENT = re.compile(rf'OP (main|side|check|open|stream) ({STAGES}) op=({TOKEN}) at=({NUMBER})')
REQUEST = re.compile(
    rf'(GET|POST) ({ROUTES}) ([0-9]{{1,3}}) ({NUMBER}) B ({NUMBER}) ms id=({TOKEN}) at=({NUMBER})'
    rf'(?: op=({TOKEN}))?(?: conn=({TOKEN}),([1-9][0-9]{{0,8}}))?'
    rf'(?: rcp_ms=(-?{NUMBER}(?:,-?{NUMBER}){{4}}))?'
    rf'(?: gw_us=({NUMBER}),({NUMBER}),({NUMBER}) B=({NUMBER}),({NUMBER}))?')


def covered(intervals):
    """Elapsed time covered by any request. Do not add overlap twice."""
    total = end = 0
    for left, right in sorted(intervals):
        total += max(0, right - max(left, end))
        end = max(end, right)
    return total


def analyze(lines):
    operations = defaultdict(lambda: dict(kind=None, stages=[], requests=[]))
    requests = set()
    connections = defaultdict(set)
    skipped = 0
    if len(lines) > 97:
        raise ValueError('expected one network journal')
    for line in lines:
        if line == '网络诊断 · 详细':
            continue
        event = EVENT.fullmatch(line)
        if event:
            kind, stage, op, stamp = event.groups()
            group = operations[op]
            if group['kind'] not in (None, kind) or (stage == 'begin' and group['stages']):
                raise ValueError('conflicting operation')
            group['kind'] = kind
            group['stages'].append([stage, int(stamp)])
            continue
        match = REQUEST.fullmatch(line)
        if not match:
            skipped += 1
            continue
        method, route, status, size, elapsed, token, start, op, conn, seq, phases, gw, auth, work, raw, sent = match.groups()
        if token in requests:
            raise ValueError('repeated request id')
        requests.add(token)
        start, elapsed = int(start), int(elapsed)
        row = dict(method=method, route=route, status=int(status), bytes=int(size),
                   start_ms=start, elapsed_ms=elapsed, request=token)
        if phases:
            row['rcp_ms'] = list(map(int, phases.split(',')))
        if gw and 200 <= int(status) < 300:
            # Device endpoints have millisecond resolution. Widen both by
            # one tick. No half-RTT estimate and no cross-operation clock fit.
            a, b, c = int(gw), int(auth), int(work)
            lo = a+b+c-(start+elapsed+1)*1000
            hi = a-(start-1)*1000
            if lo > hi:
                raise ValueError('impossible time bounds')
            row.update(offset_us=[lo, hi], auth_us=b, handler_us=c, raw_bytes=int(raw), encoded_bytes=int(sent))
            if conn:
                if int(seq) in connections[conn]:
                    raise ValueError('duplicate connection sample')
                connections[conn].add(int(seq))
                row.update(handler_connection=conn, sample_index=int(seq))
        operations[op or 'unassigned']['requests'].append(row)
    for op, group in operations.items():
        rows = group['requests']
        intervals = [(r['start_ms'], r['start_ms']+r['elapsed_ms']) for r in rows]
        group['request_union_ms'] = covered(intervals)
        group['received_bytes'] = sum(r['bytes'] for r in rows)
        group['missing_gateway_samples'] = sum('offset_us' not in r for r in rows)
        stages = group['stages']
        begin = next((t for name, t in stages if name == 'begin'), None)
        if begin is not None:
            group['relative_ms'] = [[name, t-begin] for name, t in stages]
        bounds = [r['offset_us'] for r in rows if 'offset_us' in r]
        group['clock'] = 'unavailable'
        if op != 'unassigned' and bounds:
            lo, hi = max(b[0] for b in bounds), min(b[1] for b in bounds)
            span = max(b for _, b in intervals)-min(a for a, _ in intervals)
            if span > 10000:
                group['clock'] = 'split-long-window'
            elif lo > hi:
                group['clock'] = 'inconsistent'
            else:
                group.update(clock='interval', offset_us=[lo, hi], uncertainty_us=(hi-lo)/2)
    return dict(operations=dict(operations), ignored_lines=skipped, requests=len(requests),
                handler_connections=len(connections), repeated_handler_samples=sum(len(v)-1 for v in connections.values()))


if __name__ == '__main__':
    try:
        data = sys.stdin.buffer.read(65537)
        if len(data) > 65536:
            raise ValueError('input too large')
        result = analyze(data.decode('utf8').splitlines())
        if not result['operations']:
            raise ValueError('no samples')
        print(json.dumps(result, indent=2))
    except (ValueError, UnicodeError):
        sys.exit('需要一段不超过 96 条、编号互异的详细网络记录。请单独导出同一档的本机记录。')
