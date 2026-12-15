"""Build an offline report from allowlisted numeric fields, never from raw HTTP logs."""
import argparse
from collections import Counter
from hashlib import sha256
from html import escape
import json
import math
from pathlib import Path
import re
from statistics import median


def rows(name):
    path = root / (name + '.jsonl')
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def fmt(n):
    return (f'{n:.5f}' if 0 < abs(n) < 1 else f'{n:,.2f}') if isinstance(n, float) else f'{n:,}' if type(n) is int else str(n)


def pct(a, p=.95):
    return sorted(a)[math.ceil(len(a)*p)-1] if len(a) >= 20 else '—'


def table(labels, data, css=''):
    head = ''.join('<th>'+escape(x)+'</th>' for x in labels.split('|'))
    body = ''.join('<tr>'+''.join('<td>'+escape(fmt(x))+'</td>' for x in row)+'</tr>' for row in data)
    return f'<div class="scroll"><table class="{css}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def section(title, body):
    return '<section><h2>'+escape(title)+'</h2>'+body+'</section>'


def block(title, body):
    return '<details><summary>'+escape(title)+'</summary>'+body+'</details>'


def numeric(values):
    return [v for v in values if type(v) in (int, float) and math.isfinite(v)]


def header(run):
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>私网工作台 · 性能证据</title><style>
*{box-sizing:border-box}body{margin:0;color:#122d36;background:#f1f5f3;font:16px/1.7 system-ui,sans-serif}
main,header>div{max-width:1140px;margin:auto;padding:24px}header{background:#123941;color:#f4fffb;padding:24px 0}
header span{letter-spacing:2px;color:#86dccc;font-size:13px}h1{font-size:clamp(26px,4vw,44px);line-height:1.25;margin:16px 0}
h2{font-size:22px;line-height:1.35;margin:0 0 16px}h3{font-size:16px;margin:18px 0 6px}
section,.card{background:white;border:1px solid #dce5df;border-radius:16px;padding:24px;margin-bottom:18px;min-width:0}
.grid{display:grid;gap:16px;grid-template-columns:repeat(3,1fr)}.card b{display:block;font-size:28px;color:#086c61}
p{margin:10px 0;color:#445e65}header p{color:#d2ebe4}.alert{padding:13px 16px;background:#fff2db;color:#794400;border-radius:9px}
.scroll{max-width:100%;overflow:auto}table{border-collapse:collapse;width:100%;text-align:left;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:10px 12px;vertical-align:top;border-bottom:1px solid #e5ecea;min-width:90px}th{background:#eef6f3;color:#316258;font-weight:600}
td:first-child{font-weight:600}tr:hover{background:#f5faf9}summary{cursor:pointer;font-weight:600;padding:14px 0;color:#12615b}
select,input{padding:9px;border-radius:8px;border:1px solid #b6cdc7;margin:4px;font:inherit;max-width:100%;background:white;color:#163d44}
code{overflow-wrap:anywhere}small{color:#506c73}details+details{border-top:1px solid #e5ecea}
.bar{height:10px;background:#e1edea;border-radius:8px;overflow:hidden}.bar i{display:block;height:100%;background:#148573}
.track{display:grid;grid-template-columns:110px minmax(100px,1fr) 100px;gap:12px;align-items:center;font:13px/2 monospace}
#flow{max-height:370px;overflow:auto;margin-top:14px}a{color:#006c62}nav a{margin-right:20px;font-weight:600}
@media(max-width:700px){.grid{grid-template-columns:1fr;gap:0}section,.card{padding:15px}main,header>div{padding:12px}table{min-width:680px}.track{grid-template-columns:75px 1fr 76px;gap:4px}}
</style><header><div><span>LINUX　/　HARMONYOS　 ·　""" + escape(run) + """</span>
<h1>正文恢复、发送与私网等待</h1><p>隔离实验记录 · 本机数据 · 无外部资源</p></div></header><main>
<nav><a href="#body">正文</a><a href="#net">网络</a><a href="#trace">请求</a><a href="#device">真机矩阵</a><a href="#audit">验收</a></nav>
<p class="alert">设备受阻 · 本轮 HDC 未发现 MatePad Mini，未覆盖安装。W0 与 S1–S7 真机指标均未测。实际业务直连、DERP 和峰值 MB/s 来源未知，无法确认中继影响。真实蜂窝另验。</p>"""


def growth_chart(versions):
    # Compare the same synthetic bytes, never stack decoded text on top of JSON.
    series = []
    for data in versions:
        text = raw = added = 0
        curve = []
        for step in data[:32]:
            if not step['complete'] or type(step['added']) is not int or step['added'] < 0:
                raise ValueError('invalid growth sample')
            added += step['added']
            for frame in step['frames']:
                if not all(type(frame[k]) is int for k in ('bytes', 'bodyBytes')) or not 0 <= frame['bodyBytes'] <= frame['bytes']:
                    raise ValueError('invalid growth counters')
                text += frame['bodyBytes']
                raw += frame['bytes']
            if added != step['sourceBytes'] or text < added+1:
                raise ValueError('growth bytes do not reconcile')
            curve.append([added+1, text, raw])
        series.append(curve)
    if [v[0] for v in series[0]] != [v[0] for v in series[1]]:
        raise ValueError('different growth workloads')
    return """<h3>累计新增正文与传输量</h3>
    <label>对照 <select id="chartVersion"><option value="both">前后同轴</option><option value="1">仅候选</option>
    <option value="0">仅基线</option></select></label>
    <label>累计至第 <input type="range" id="through" min="1" max="32" value="32"> <output id="throughLabel">32</output> 步</label>
    <div class="scroll"><svg id="growthPlot" role="img" aria-label="32 步累计有效文字、传输文字和 JSON 字节" viewBox="0 0 820 285" style="width:100%;min-width:570px"></svg></div>
    <p>黑色虚线为唯一文字，含首个问题。橙色为基线，绿色为候选。实线表示收到的文字，点线表示完整 JSON。切到单版可放大查看。</p>
    <div id="growthTotals" aria-live="polite"></div>
    <small>有效、重复占比的分母均为累计文字。JSON 其余字节包括编码、元数据与其他字段，单列且不推定为重复。仅统计下行响应体。</small>
    <script>
    (() => {
      const curves="""+json.dumps(series)+""";
      const get=id=>document.getElementById(id),svg=get('growthPlot');
      function put(tag,attrs,label){
        const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
        for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);
        if(label!==undefined)node.textContent=label;
        svg.append(node);
      }
      function paint(){
        const version=get('chartVersion').value,n=Number(get('through').value);
        const ids=version==='both'?[0,1]:[Number(version)],colors=['#b64d13','#087568'];
        const max=Math.max(...ids.map(i=>curves[i][31][2])),x=i=>92+699*i/32,y=b=>244-217*b/max;
        get('throughLabel').textContent=n;svg.replaceChildren();
        for(let k=0;k<=4;k++){
          const amount=max*k/4;
          put('line',{x1:92,x2:791,y1:y(amount),y2:y(amount),stroke:'#dee7e6'});
          put('text',{x:83,y:y(amount)+5,'text-anchor':'end','font-size':14},(amount/1000).toFixed(1));
          put('text',{x:x(k*8),y:270,'text-anchor':'middle','font-size':14},k*8);
        }
        put('text',{x:5,y:14,'font-size':13},'kB');
        put('line',{x1:x(n),x2:x(n),y1:23,y2:245,stroke:'#75858c'});
        function path(i,j,c,d){
          const points=[[x(0),y(0)],...curves[i].map((v,k)=>[x(k+1),y(v[j])])];
          put('polyline',{points:points.map(v=>v.join(',')).join(' '),fill:'none',stroke:c,'stroke-width':2.7,'stroke-dasharray':d});
          put('circle',{cx:x(n),cy:y(curves[i][n-1][j]),r:4,fill:c});
        }
        for(const i of ids){path(i,2,colors[i],'2 4');path(i,1,colors[i],'none');}
        path(0,0,'#18313c','9 5');
        const list=get('growthTotals');list.replaceChildren();
        for(const i of ids){
          const [unique,body,json]=curves[i][n-1],line=document.createElement('p');
          const fmt=v=>v.toLocaleString('zh-CN')+' B',pct=v=>(v*100/body).toFixed(1)+'%';
          line.textContent=(i?'候选':'基线')+'　有效 '+fmt(unique)+'（'+pct(unique)+'）　重复 '+fmt(body-unique)+'（'+pct(body-unique)+'）　其余 '+fmt(json-body)+'　总计 '+fmt(json);
          list.append(line);
        }
      }
      get('through').oninput=paint;get('chartVersion').onchange=paint;paint();
    })();
    </script>"""


def payload(report):
    before, after = rows('before'), rows('final')
    gb, ga = rows('growth-base'), rows('growth-final')
    if not all((before, after, gb, ga)):
        raise ValueError('missing comparison data')
    key = lambda r: (r['points'], r['fault'], r['iteration'])
    if Counter(map(key, before)) != Counter(map(key, after)) or [r['step'] for r in ga] != list(range(1, 36)) or [r['step'] for r in gb] != list(range(1, 36)):
        raise ValueError('unpaired or incomplete data')
    good = lambda r: r['complete'] and r['copy'] and (not r['fault'] or r['dropped'])
    counts = [sum(bool(good(i)) for i in data) for data in (before,after)]
    growth = []
    for name, data in [('基线',gb),('候选',ga)]:
        fs = [f for i in data[:32] for f in i['frames']]
        amount = sum(f['bodyBytes'] for f in fs)
        growth.append([name,len(fs),data[31]['sourceBytes'],amount,sum(f['bytes'] for f in fs),
                       f"{100*(1-(data[31]['sourceBytes']+1)/amount):.1f}%",sum(i['complete'] for i in data)])
    savings = 100*(1-growth[1][3]/growth[0][3])
    report += f"""<div class="grid"><div class="card">完整且复制模型一致<b>{counts[1]} / {len(after)}</b>基线 {counts[0]} / {len(before)}</div>
    <div class="card">32 步增长 · 文本字节降幅<b>{savings:.1f}%</b>含问题与预览，未含 HTTP 头</div>
    <div class="card">真机对照覆盖<b>未测</b>签名校验与安装分开记录</div></div><div id="body"></div>"""
    sizes = sorted(set(i['points'] for i in after))
    if any(type(item[key]) is not int for item in before+after for key in ('points','raw','requests','gzipCandidate')):
        raise ValueError('invalid size counters')
    bysize = []
    for size in sizes:
        a,b = [[i for i in data if i['points']==size] for data in (before, after)]
        x,y = [next(r for r in v if not r['fault']) for v in (a,b)]
        bysize.append([size,len(a),sum(map(good,a)),sum(map(good,b)),x['requests'],y['requests'],x['raw'],y['raw'],y['gzipCandidate']])
    report += section('01　正文的第一个缺口',"""<p>基线在最后一次详情读取返回 502 后丢掉此前连续片段，仅留下预览。新版核对版本、总长和 Unicode 游标，临时错误只补一次缺块。持续失败保留可读前缀并提供重读入口。旧网关无总长时无法识别合法游标下的过早结束。</p>"""+
                      table('条件|每版尝试|基线完整|候选完整|候选缺失',[
                          [label, len(y),sum(map(good,x)),sum(map(good,y)),len(y)-sum(map(good,y))]
                          for flag,label in [(False,'正常'),(True,'丢一次末片')]
                          for x,y in [([i for i in before if i['fault']==flag],[i for i in after if i['fault']==flag])]])+
                      block('按码点检查请求数与字节',table('码点|每版 n|前完整|后完整|前请求|后请求|前 JSON B|后 JSON B|后 gzip 候选 B',bysize)+
                            '<p>每版 n 包含正常及注入尝试。请求和字节只列正常单次值。生产 Timeline 和 ArkTS 阅读模型通过管道连接。字节为紧凑 JSON 重编码，含合成身份与目录。gzip 只做逐体试算。RCP 当前请求 identity。未包含 HTTP、TLS、隧道和线路开销。系统剪贴板、引用投递、视觉块和实际帧未测。</p>')+
                      '<h3>同一回答逐步增加，再改写中部、缩短和原样刷新</h3>'+table('版本|请求数|终态正文 B|累计文本 B|累计 JSON B|重复文本|35 步一致',growth)+
                      '<p>前 32 步每步增加 4128 字节。重复率扣除唯一问题的 1 字节和末态正文。旧版重复传整条，新版只在授权页验证前缀后续取，预览用 heldText 复用。变化时重新核对，不在日志保存内容或内容摘要。稳定刷新返回文本字节为 '+fmt(sum(f['bodyBytes'] for f in ga[-1]['frames']))+'。这说明重复传输可复现，无法推断用户实际 WiFi 峰值。</p>'+growth_chart([gb,ga]))
    return report


def losses():
    data = []
    for name in ['S2', 'S3']:
        for row in rows('loss-' + name):
            if row.get('profile') != name or 'serial_drops' not in row:
                continue
            for version, times, drops in zip(('基线', '候选'), row['serial_ms'], row['serial_drops']):
                assert len(times) == len(drops)
                for loss, label in [(False, '未观察到丢包'), (True, '观察到丢包')]:
                    samples = [ms for ms, deltas in zip(times, drops) if bool(sum(deltas)) == loss]
                    vals = numeric(samples)
                    data.append([name, version, label, len(samples), len(samples) - len(vals),
                                 median(vals) if vals else '—', max(vals) if vals else '—'])
    if not data:
        return ''
    return block('独立复测 · 按单次探测窗口丢包分组',
                 table('档位|版本|队列计数|n|失败|中位 ms|最大 ms', data, 'profiles') +
                 '<p>该批不并入上面的主对照。每次序列前后读取两条 netem 队列。统计窗口包含建立连接、预热与关闭，测量耗时仅含串行传输。分组相关性不能证明某一帧的重传代价。</p>')


def network():
    first = rows('paired')
    results, calib, traffic = [],[],[]
    for p in range(1,7):
        name = f'S{p}'
        group = [row for row in first+rows('pair-'+name) if row.get('profile')==name and 'serial_ms' in row]
        if not group:
            continue
        target = group[0]['target']
        assert all(r['target']==target and r['sizes']==group[0]['sizes'] for r in group)
        warm = numeric([v for row in group for v in row['warm']])
        new = numeric([v for row in group for v in row['new_tcp']])
        samples = [[x for row in group for x in row['serial_ms'][i]] for i in (0,1)]
        a,b = map(numeric,samples)
        if not a or not b:
            results.append([name,'无成功样本'])
            continue
        def spread(v):
            return f'{median(v):.1f} / {fmt(pct(v))}'
        delta = f'{100*(1-pct(b)/pct(a)):.1f}%' if min(len(a),len(b))>=20 else '—'
        results.append([name,str(len(samples[0]))+' / '+str(len(samples[1])),spread(a),spread(b),delta,
                        f'{min(a):.0f}–{max(a):.0f}',f'{min(b):.0f}–{max(b):.0f}',
                        str(len(samples[0])-len(a))+' / '+str(len(samples[1])-len(b))])
        changes = [sum(r['after'][i]['drops']-r['before'][i]['drops'] for r in group) for i in (0,1)]
        speeds = [median([r['size']*.008/r[direction] for r in group if type(r[direction]) in (float,int)]) for direction in ('download_ms','upload_ms')]
        calib.append([name,' / '.join(map(str,target)),len(warm),spread(warm),median(new),*speeds,' / '.join(map(str,changes))])
        traffic.append([name,*[sum(r['after'][i]['bytes']-r['before'][i]['bytes'] for r in group) for i in (0,1)],
                        *[sum(seq) for seq in group[0]['sizes']],*[len(seq) for seq in group[0]['sizes']]])
    for row in first:
        if row.get('profile')=='S7':
            calib.append(['S7',' / '.join(map(str,row['target'])),len(row['warm']),median(numeric(row['warm'])),'—','—','—','—'])
    restored = [r for r in first if r.get('profile')=='restored' and not r['qdisc']]
    cut = [r for r in first if r.get('profile')=='cut']
    note = '未验证'
    if cut and restored and cut[0].get('outage')=='TimeoutError' and numeric([cut[0]['reconnect']]):
        note = f"断流超时后 S1 新连接 {cut[0]['reconnect']} ms，清除队列后新连接 {restored[0]['new_tcp']} ms。"
    return '<div id="net"></div>'+section('02　隔离 Linux TCP · 10 万码点',
        """<p>新网络命名空间内只有 lo。每次新建 TCP 探测一次后计时，顺序传输各帧同长零字节，最后一帧读完停表。前后交替。无实际模型、HTTP、tsnet、设备或业务。中位数和最近秩 P95 单位为毫秒，不足 20 份不列 P95。</p>
        <label>网络 <select id="profile"><option value="">全部</option>"""+''.join(f'<option>S{i}</option>' for i in range(1,8))+"""</select></label>"""+
        table('档位|n 前 / 后|前 P50 / P95|后 P50 / P95|P95 降幅|前范围|后范围|失败前 / 后',results,'profiles')+
        """<p>等带宽组 S1 与 S4 的变化包含 TCP 拥塞窗口和传输等待。S2、S3 首批 10 对中候选最大值更高，保留重传长尾。补测与首批共享种子，样本非完全独立，跨档不计算优化率。</p>"""+
        block('目标与生效值 · 分方向计数',table('档位|目标 RTT / ↓ / ↑ / 丢包 %|暖 n|暖 P50 / P95|新建中位|有效 ↓|有效 ↑|丢包数 ↓ / ↑',calib,'profiles')+
              '<p>单向独立丢包，速率单位 Mbps。有效速度包含 512 KiB 请求往返、慢启动和重传，不能证明带宽上限已经跑满。S7 在一条连接上切换 50、500、150 ms，双向各加 5 ms 抖动。每段四次，仅校准，无前后性能对照。</p>'+
              table('档位|队列下行 B|队列上行 B|前负载 B|后负载 B|前串行次数|后串行次数',traffic,'profiles')+
              '<p>队列统计包含校准、并发、新连接和所有配对尝试，单次负载仅为一条请求链的响应字节。无法分摊真实线路与重传开销。</p>')+
        losses() + '<p>'+escape(note)+(' 强制终止后宿主 lo 配置相同，未发现可见持有者。' if rows('isolation')==[dict(killed=True,hostLoopbackUnchanged=True,visibleNamespaceHolders=0)] else '')+'</p>')


def trace():
    data = []
    for name in ['growth-base','growth-final']:
        data.append([[[f['mode'],round(f['start'],4),round(f['end'],4),f['bytes']] for f in r['frames']
                       if f['mode'] in ('auth','catalog','recent','body')] for r in rows(name)])
    if any(type(n) not in (int,float) or not math.isfinite(n)
           for version in data for step in version for frame in step for n in frame[1:]):
        raise ValueError('invalid frame measurements')
    return '<div id="trace"></div>'+section('03　增长请求瀑布 · 本机管道',
        """<label>版本 <select id="ver"><option value="1">候选</option><option value="0">基线</option></select></label>
        <label>步骤 <input id="step" type="number" min="1" max="35" value="32"></label>
        <label>接口 <select id="route"><option value="">全部</option><option>auth</option><option>catalog</option><option>recent</option><option>body</option></select></label>
        <div id="flow"></div><small>横轴为单次刷新内相对毫秒数。条宽含管道与解析等待。极短调用保留最小可见宽度。</small><div id="rank"></div>
        <script>const data="""+json.dumps(data).replace('<','\\u003c')+""";
        const el=id=>document.getElementById(id);
        function draw(){
        const all=data[+el('ver').value], group=all[Math.min(35,Math.max(1,Math.floor(+el('step').value)))-1];
        const end=Math.max(...group.map(f=>f[2]),.001),filter=f=>!el('route').value||el('route').value===f[0];
        el('flow').replaceChildren();
        for(const [name,start,stop,bytes] of group.filter(filter)){
          const row=document.createElement('div');row.className='track';
          const head=document.createElement('span');head.textContent=name+' '+start.toFixed(2);
          const bar=document.createElement('div');bar.className='bar';const fill=document.createElement('i');
          fill.style.marginLeft=100*start/end+'%';fill.style.width=Math.max(.5,100*(stop-start)/end)+'%';
          bar.append(fill);row.append(head,bar,bytes+' B');el('flow').append(row);
        }
        const sums=new Map();
        for(const [name,a,b,bytes] of all.flat().filter(filter)){
          const r=sums.get(name)||[0,0,0];r[0]++;r[1]+=bytes;r[2]+=b-a;sums.set(name,r);
        }
        el('rank').textContent='35 步累计　'+[...sums].sort((a,b)=>b[1][1]-a[1][1]).map(([n,[c,s,t]])=>n+'　'+c+' 次 / '+s.toLocaleString()+' B / '+t.toFixed(2)+' ms').join('　·　');
        }
        for(const id of ['step','ver','route'])el(id).oninput=draw;draw();
        el('profile').onchange=()=>document.querySelectorAll('.profiles tbody tr').forEach(r=>r.hidden=!!el('profile').value&&el('profile').value!==r.cells[0].textContent);
        </script>""")


def sending():
    data = rows('send-' + args.evidence) if args.evidence else []
    if not data:
        return ''
    attempts = Counter((r['delay'], r['iteration'], r['variant']) for r in data)
    if attempts != Counter((d, n, i) for d in (30, 200, 0) for n in range(20) for i in (0, 1)):
        raise ValueError('expected 20 send pairs per condition')
    result = []
    for delay in (30, 200, 0):
        for variant, name in enumerate(['基线', '候选']):
            sample = [r for r in data if r['variant'] == variant and r['delay'] == delay]
            def times(field):
                values = numeric([r.get(field) for r in sample if r['success']])
                if not values:
                    return '—'
                return fmt(median(values)) + ' / ' + fmt(pct(values))
            result.append([name, delay if delay else '丢回执', len(sample), sum(not r['success'] for r in sample),
                           sum(r['posts'] != 1 for r in sample), sum(r['unknown'] for r in sample),
                           median([len(r['frames']) for r in sample]), times('local'), times('pending'), times('notice')])
    return section('主聊发送 · 固定接口等待', """
        <p>与网络模拟分开。每次在内存 SQLite 新建独立合成会话，执行两次紧邻的提交动作。实际调用输入控制器、草稿登记、阅读器和回执结算。仅在适配器注入 30 或 200 ms 固定等待。零等待组让唯一的写请求丢失回执。每版每组 20 次，交替先后。</p>""" +
        table('版本|每次等待 ms|n|行为不符|写次数异常|待确认|调用中位|核对摘要|登记回调|结果回调', result) +
        """<p>时延为从首次进入提交方法起算的 P50 / P95，单位毫秒。基线没有摘要和登记回调。写次数不等于一次记异常，回执丢失时进入待确认属于正确行为。结果回调是测试适配器与本机结算完成，真实业务受理、T1、T2、T10 显示帧均未知。</p>
        <p>普通主聊串行请求由 9 次减为 6 次。省去重复的身份、目录、最近页读取。仍有一次实时核验、回执预检、写前身份和 CSRF 核验以及单次写入。摘要先于保存，登记之后才可另写下一条。回放不含工作区文件引用、真实网络、服务排队、模型或工具时间。</p>""")


def bench():
    overhead, soak = rows('overhead'), rows('soak')
    results = []
    for flag in [False, True]:
        sample = [row['elapsed'] for row in overhead if row['detail']==flag]
        if sample:
            results.append(['Linux 请求', '详细' if flag else '关闭', len(sample), round(median(sample),4),round(pct(sample),4) if len(sample)>=20 else '—',round(max(sample),4)])
    for level in range(3):
        sample = [row['elapsed']/2500 for row in soak if row['level']==level]
        if sample:
            results.append(['Node 模拟每次', ['关闭','轻量','详细'][level],len(sample),round(median(sample),5),'—',round(max(sample),5)])
    meta = ''
    if soak:
        meta = '，'.join(f"{field} {min(r[field] for r in soak):,}–{max(r[field] for r in soak):,}" for field in ('heap','rss','fds','threads','open'))
        meta = f"累计 {soak[-1]['observed']:,} 个分片事件。"+meta+'。堆和 RSS 单位为字节，open 为每轮结束存活模拟请求数。'
    return section('04　诊断开销与资源观察',table('环境|模式|批数|中位 ms|P95 ms|最大 ms',results)+
                   '<p>Unix 套接字每次新连，预热 5 对后随机交替。Node 注入内存 RCP，每批 2500 次请求与分片解析，批间显式 GC。'+meta+
                   '短时测试无法验证设备长期内存、温度和长帧。RCP、Go 节点、模型等待与工具耗时没有实机采样。</p>')


def manifest():
    result = []
    for label,rev,hap in [('基线',args.base,args.base_hap),('候选',args.candidate,args.hap)]:
        if not re.fullmatch('[0-9a-f]{7,40}',rev):
            raise ValueError('expected Git hash')
        result.append([label,rev,sha256(hap.read_bytes()).hexdigest() if hap else '未提供'])
    tests = []
    tag = args.evidence
    if tag:
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,48}', tag):
            raise ValueError('invalid evidence suffix')
        revision = (root / ('revision-' + tag)).read_text().strip()
        if not re.fullmatch('[0-9a-f]{40}', revision) or not revision.startswith(args.candidate):
            raise ValueError('evidence belongs to a different revision')
    for key in ['backend','desktop','harmony','check','build','go','boundaries','notes','reading']:
        name = key + '-' + tag if tag else key
        rc = root / (name+'.rc')
        log = root / name
        state = '未测' if not tag or not rc.exists() or not log.is_file() or not log.stat().st_size else (
            '通过' if rc.read_text().strip()=='0' else '失败')
        values = []
        if tag and log.exists():
            txt = log.read_text(errors='replace')
            for pat,label in [(r'Ran (\d+) tests','总计'),(r'ℹ tests (\d+)','总计'),(r'ℹ pass (\d+)','通过'),
                              (r'skipped=(\d+)','跳过'),(r'ℹ skipped (\d+)','跳过'),(r'ok: (\d+) note','笔记')]:
                match = re.search(pat,txt)
                if match:
                    values.append(label+' '+match[1])
        tests.append([name,state,'　'.join(values)])
    reading = []
    for label, file in [('基线', 'base-reading')] + ([('候选', 'reading-'+tag)] if tag else []):
        path = root / file
        if not path.exists():
            continue
        for row in (json.loads(line) for line in path.read_text().splitlines() if line.startswith('{')):
            if 'size' in row:
                reading.append([label,row['size'],row['first']['n'],row['first']['p50'],row['first']['p95'],
                                row['paragraphs']['total']['p95'],row['openCode']['total']['p95']])
    return section('05　版本与回归',table('构建|源码提交|签名调试包 SHA-256',result)+
                   '<p>版本号保持不变。构建校验包含证书、profile、资源与原生模块。未安装、未替换运行网关。Node 总集与鸿蒙集有重叠，不能相加。后端 source-only 未执行 Swift 和 Windows 原生夹具。</p>'+
                   table('本地证据文件|状态|统计',tests)+
                   (block('本机阅读投影 · Node 毫秒',
                         table('版本|消息|首屏 n|首屏 P50|首屏 P95|段落 P95|代码 P95',reading)+
                         '<p>每个规模预热 8 轮，段落和代码各 720 次。单次运行易受 CPU 调度与 GC 影响，不能换算为真机帧耗时。</p>') if reading else ''))


def main():
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', args.date):
        raise ValueError('expected measurement date')
    versions = manifest()
    html = payload(header(args.date))+network()+trace()+bench()+versions+sending()
    html += Path(__file__).with_name('review.html').read_text()
    (root/'report.html').write_text(html+'</main></html>')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--date', required=True)
    parser.add_argument('--base', required=True)
    parser.add_argument('--candidate', required=True)
    parser.add_argument('--base-hap', type=Path)
    parser.add_argument('--hap', type=Path)
    parser.add_argument('--evidence', help='test suffix with matching revision-<suffix> file')
    args = parser.parse_args()
    root = args.root
    main()
