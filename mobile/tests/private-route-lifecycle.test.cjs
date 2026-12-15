'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { stripTypeScriptTypes } = require('node:module');
const read = file => fs.readFileSync(__dirname + '/../' + file, 'utf8');
const android = file => read('android/src/io/github/try2love/codexbridge/' + file + '.java');
const ios = read('ios/BridgePreview/App.swift');
const index = read('harmony/entry/src/main/ets/pages/Index.ets');
function section(text, start, end) {
  const from = text.indexOf(start), to = text.indexOf(end, from);
  assert.ok(from >= 0 && to > from, start);
  return text.slice(from, to);
}
test('Harmony coalesces route bursts, preserves healthy routes and settles a switch during open', () => {
  const timers = new Map(), events = [];
  let serial = 0, pauses = 0;
  const context = vm.createContext({
    clearTimeout: id => timers.delete(id),
    setTimeout: fn => { timers.set(++serial, fn); return serial; }
  });
  const methods = section(index, '  private pauseWrites()', '  private cancelConnection()') +
    section(index, '  private pendingRoute:', '  private async resumePrivate(') +
    section(index, '  private networkChanged()', '  private async openNotification(');
  vm.runInContext(stripTypeScriptTypes('class Page {' + methods + '} globalThis.page = new Page()'), context);
  const page = Object.assign(context.page, {
    downloads: {pause: () => pauses++},
    appForeground: true, connected: true, streams:new Map(), network: {available: true, route: 'wifi'},
    privateNet: {stop: () => events.push('stop'), routeCurrent: () => page.network.route === 'wifi'},
    channel: {check() {}, enroll() {}}, notifications: {visibility: v => events.push(v)},
    resumePrivate: () => { if (!page.privateNet.routeCurrent()) events.push('open'); }
  });
  function flush() { assert.equal(timers.size, 1); const [fn] = timers.values(); timers.clear(); fn(); }
  page.networkChanged(); page.networkChanged(); assert.equal(pauses, 0); page.network.available = false; page.networkChanged();
  page.network.available = true; page.networkChanged(); flush();
  assert.deepEqual(events, []);
  page.network.route = 'cellular'; page.opening = true; page.networkChanged(); flush();
  assert.deepEqual(events, []);
  page.opening = false; page.settleRoute(); page.settleRoute();
  assert.deepEqual(events, [false, 'stop', 'open']);
  assert.equal(pauses, 1);
  page.network.available = false; page.networkChanged(); flush();
  assert.deepEqual(events.slice(3), [false, 'stop']);
  assert.equal(pauses, 2);
  assert.equal(page.resumeBlocked, true);
  assert.equal(page.reconnectText, '网络不可用');
});
test('Android checks the selected route before publishing, bounds the override and fences old documents', () => {
  const network = android('PrivateNetwork'), activity = android('MainActivity');
  assert.match(network, /Collections.sort\(addresses\)/);
  assert.match(network, /postDelayed\(timeout,Math.min\(8000,[\s\S]*setProxyOverride[\s\S]*generation!=ticket[\s\S]*route.equals\(snapshot\(owner\)\)[\s\S]*port=selected/);
  assert.match(activity, /onLinkPropertiesChanged.*postDelayed\(routeChanged,400\)/);
  assert.match(section(activity, ' private void resumePrivate()', ' private final Runnable routeChanged'),
    /needsOpen[\s\S]*page==web.*ticket==generation.*document==documentEpoch[\s\S]*sameOrigin[\s\S]*bridge-private-ready/);
  assert.doesNotMatch(section(activity, ' void checkComputers()', ' void manualAddress()'), /GatewayProbe|postDelayed|sweep\(/);
  assert.match(android('NotificationReceiver'), /PrivateNetwork.selected\(computer.origin\)/);
});
test('iOS keeps transient focus loss separate from background shutdown and verifies path migration', () => {
  assert.doesNotMatch(section(ios, 'private func inactive()', 'private func cancelSync()'), /Tailnet.shared.close/);
  assert.match(section(ios, 'private func offlineBackground()', 'private func closeOfflineReader'), /!Tailnet.shared.authorizing.*Tailnet.shared.close/);
  const recovery = section(ios, 'private func recoverPrivate(', 'private func watchChannels()');
  assert.match(recovery, /web === page.*generation == ticket[\s\S]*offlineDocument == document[\s\S]*GatewayURL.same[\s\S]*bridge-private-ready/);
  assert.match(recovery, /probe.start\(base\)[\s\S]*privateProbe === probe[\s\S]*if online \{ restored\(\) \} else \{ reopen\(\) \}/);
  assert.doesNotMatch(section(ios, 'private func checkComputers()', 'private func manualAddress()'), /GatewayReachability|Timer|sweep\(/);
  assert.match(ios, /notificationOrigins.filter \{ \$0 == Tailnet.shared.active/);
});

function recoveryFixture(){
  const base='https://fixture.example.ts.net',events=[];
  const context=vm.createContext({GatewayUrl:{privateRoutes:new Set([base])},NotificationRoute:{pending:''},clearTimeout});
  const methods=
    section(index,'  private launchGeneration:', '  private prepareChat(')+
    section(index,'  private pauseWrites()', '  private async startPrivate(')+
    section(index,'  private checkLocalReading(', '  private async forgetPrivate(');
  vm.runInContext(stripTypeScriptTypes('class Page {'+methods+'} globalThis.page=new Page()'),context);
  let finish,connected=false;
  const page=Object.assign(context.page,{
    appForeground:true,connected:true,workspaceOpen:true,reading:{},streams:new Map(),activeOrigin:base,resumeRevision:0,
    guard:{generation:1,accepts:(_base,_url,revision)=>revision===page.guard.generation},
    resumeWorkspace:()=>events.push('resumed'),
    privateNet:{connected:()=>connected,stop:()=>{connected=false;events.push('stop');}},
    startPrivate:()=>new Promise(resolve=>{finish=ok=>{connected=ok;resolve(ok);};}),
    identity:{cancelResume(){},readable:async()=>true,verifyResume:async()=>true,detach:()=>events.push('detach')},
    notifications:{detach:()=>events.push('notifications')},showFailure:message=>{page.connected=false;events.push(message);},
    notificationTap:()=>{},publishState:()=>{},updateForeground:()=>{}
  });
  return {page,events,finish:ok=>finish(ok)};
}

test('Harmony A06 a covered workspace during a warm reconnect never releases commands before a fresh proof',async()=>{
  const f=recoveryFixture(),page=f.page;
  let verify;
  page.identity.verifyResume=()=>new Promise(resolve=>{verify=resolve;});
  const first=page.resumePrivate();await page.resumePrivate();await new Promise(setImmediate);
  assert.equal(page.cover,true);assert.equal(page.resumeBlocked,true);assert.equal(page.localResume,true);
  f.finish(true);await new Promise(setImmediate);
  assert.equal(page.resumeBlocked,true);assert.equal(f.events.length,0);
  verify(true);await first;
  assert.equal(page.resumeBlocked,false);assert.equal(page.reconnectText,'');
  assert.equal(page.cover,false);assert.deepEqual(f.events,['resumed']);
});

test('Harmony A06 cancel, rejection and stale routes never resume native subscriptions',async()=>{
  for(const mode of ['cancel','denied','old','locked']){
    const f=recoveryFixture(),page=f.page;
    if(mode==='locked')page.identity.readable=async()=>false;
    if(mode==='denied')page.identity.verifyResume=async()=>false;
    const run=page.resumePrivate();await new Promise(setImmediate);
    if(mode==='cancel')page.cancelConnection();
    if(mode==='old'){page.guard.generation++;page.appForeground=false;}
    f.finish(mode!=='locked'&&mode!=='cancel');await run;
    assert.equal(page.resumeBlocked,true);
    assert.equal(f.events.some(event=>event==='resumed'),false);
    if(mode==='denied')assert.equal(page.connected,false);
    if(mode==='locked'||mode==='cancel'){
      assert.equal(page.connected,true);assert.equal(page.cover,true);assert.equal(page.workspaceOpen,true);
      assert.equal(page.resumeBlocked,true);assert(page.reconnectText);
    }
    if(mode==='cancel'){
      await page.resumePrivate();assert.equal(page.reconnecting,false);
      page.network={available:true};page.retryWorkspace();f.finish(true);await new Promise(setImmediate);
      assert.equal(page.cover,false);assert.equal(page.resumeBlocked,false);assert.equal(f.events.at(-1),'resumed');
    }
  }
});

test('Harmony A03 ordinary launch proceeds during slow archive initialization, notification launch checks both stores',async()=>{
  const methods=section(index,'  private launchGeneration:', '  private saveChat(')+
    section(index,'  private initialize(', '  aboutToDisappear()')+
    section(index,'  private async startWorkspace()', '  private showFailure(')+
    section(index,'  private async openNotification()', '  private async connect(');
  for(const key of ['', 'local-key']){
    const base='https://fixture.example.ts.net',connects=[],reads=[];
    const context=vm.createContext({GatewayUrl:{privateRoutes:new Set([base])},NotificationRoute:{pending:key,take:()=>key}});
    context.LocalChat={load:async(_db,ready,origin,current)=>{
      reads.push(origin);await ready;return current()?{page:{display:{theme:'dark'}}}:null;
    }};
    vm.runInContext(stripTypeScriptTypes('class Page {'+methods+'} globalThis.page=new Page()'),context);
    let archive,alerts;
    const init=async()=>{};
    const page=Object.assign(context.page,{
      appForeground:true,firstConnection:true,initialization:0,notificationRevision:0,downloads:{init},
      database:{init:()=>new Promise(done=>{archive=done;})},archive:{init,serial:fn=>fn(),forAddress:async()=>({status:'valid',gateway:'g',identity:'i'})},
      notifications:{init:()=>new Promise(done=>{alerts=done;}),route:()=>({base,gateway:'g',identity:'i',thread:'selected'})},
      privateNet:{init},store:{init,last:()=>base,list:()=>[base]},prefs:{init,enabled:name=>name==='preview'},network:{start:init},
      identity:{},applyTheme(theme){this.theme=theme;},navigation:{startup:()=>base},notificationTap(){},toast(){},
      connect:async(...args)=>{connects.push(args);page.connected=true;}
    });
    page.initialize({});page.initialize({});await new Promise(setImmediate);
    assert.equal(page.initialization,1);assert.equal(page.ready,true);assert.equal(connects.length,key?0:1);
    assert.deepEqual(reads,key?[]:[base]);assert(!page.launchChat);
    alerts();await new Promise(setImmediate);assert.equal(connects.length,key?0:1);
    archive();await new Promise(setImmediate);
    assert.equal(page.theme,key?undefined:'dark');
    assert.deepEqual(connects,key?[[base,'selected','local']]:[[base,'','local',false,true]]);
  }
});

test('Harmony elapsed timing uses only whitelisted stages, isolates old callbacks and bounds local retention',()=>{
  let now=101,id=0;
  const context=vm.createContext({util:{generateRandomUUID:()=>String(++id).padStart(8,'0')+'-private'},
    systemDateTime:{TimeType:{STARTUP:0},getUptime:type=>{assert.equal(type,0);return now;}}});
  const source=read('harmony/entry/src/main/ets/services/ReadingMetrics.ets').replace(/^import .*;$/gm,'').replace('export class','class');
  vm.runInContext(stripTypeScriptTypes(source)+'\nglobalThis.trace=new ReadingMetrics()',context);
  const trace=context.trace,first=trace.begin('冷启动');
  now+=11;trace.mark('工作台外框就绪');trace.mark('工作台外框就绪');
  const second=trace.begin('本机阅读');now+=17;
  trace.mark('可见正文',first);trace.mark('可见正文',second);trace.mark('private body');
  trace.begin('https://fixture.example.ts.net');
  assert.equal(trace.report(),'00000001  +0 ms  冷启动\n00000001  +11 ms  工作台外框就绪\n00000002  +0 ms  本机阅读\n00000002  +17 ms  可见正文');
  for(let i=0;i<100;i++){trace.begin('回前台');trace.mark('通道可用');}
  assert.equal(trace.report().split('\n').length,96);assert.doesNotMatch(trace.report(),/private|\.net|冷启动/);
});

test('Harmony warm transport failure leaves verified reading interactive, without resuming commands',async()=>{
  for(const mode of ['offline','unlocked-late','locked','stale']){
    const f=recoveryFixture(),page=f.page;
    let unlock;
    const local=new Promise(resolve=>{unlock=resolve;});
    page.identity.readable=()=>local;
    const pending=page.resumePrivate();
    if(mode==='offline')unlock(true);
    await new Promise(setImmediate);
    f.finish(false);await pending;
    if(mode==='stale')page.resumeRevision++;
    unlock(mode!=='locked');await new Promise(setImmediate);
    assert.equal(!!page.localResume,mode==='offline'||mode==='unlocked-late');
    assert.equal(page.resumeBlocked,true);assert.equal(page.cover,true);
    assert.equal(page.workspaceOpen,true);assert.equal(page.reconnecting,false);
    assert(!f.events.includes('resumed'));
  }
});
