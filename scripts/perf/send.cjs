'use strict';
// Production editor, ledger and online reader with in-memory SQLite and a
// closed synthetic transport. Delay is applied once per adapter invocation.
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {stripTypeScriptTypes}=require('node:module');
const {createContext,runInContext}=require('node:vm');
const {randomUUID}=require('node:crypto');
const {DatabaseSync}=require('node:sqlite');
const {setTimeout:pause}=require('node:timers/promises');
const assert=require('node:assert/strict');
const root='mobile/harmony/entry/src/main/ets';
const run=randomUUID(),base='fixture',id='00000000-0000-4000-8000-000000000001';
const account='c'.repeat(64),session=JSON.stringify(['codex','local',id]);
const auth={authenticated:true,enabledClients:['codex'],draftIdentity:'d'.repeat(64),csrf:'s'.repeat(43),
  sessionSync:{version:1,gatewayId:'a'.repeat(32),identity:'b'.repeat(64)}};
const meta={id,host:'local',title:'fixture',status:'idle',connected:true,draftAccountIdentity:account,access:{canSend:true},requests:[]};
const rows=[{key:'q',version:'v1',role:'user',turnId:'t',text:'Q'},{key:'a',version:'v1',role:'assistant',turnId:'t',text:'A'}];
const page={version:'page',sourceVersion:'f'.repeat(24),meta,index:rows,rows,hasMore:false};
const catalog={sessions:[meta],complete:true,remoteHosts:[],unavailableHosts:[]};
function load(dir){
  const read=path=>readFileSync(join(dir,root,path+'.ets'),'utf8').replace(/^import .*;$/gm,'').replaceAll('export ','');
  const env=createContext({Uint8Array,Promise,util:{generateRandomUUID:randomUUID,TextEncoder:class{
    encodeInto(text){return Buffer.from(text);}
  }},DeviceBinding:{cookies:()=>'fixture',load:async()=>({name:'fixture',token:'fixture'}),credential:()=>({token:'fixture'})},
    childId:/^[a-f\d]{8}(?:-[a-f\d]{4}){3}-[a-f\d]{12}$/,GatewayHttp:class{cancel(){} static begin(){return undefined;}}});
  for(const name of ['OfflineArchive','ArchiveReader','OnlineReader','ComposerCommands','NativeDraft','NativeCommands','DraftTransfer']){
    runInContext(stripTypeScriptTypes(read('services/'+name)),env);
  }
  const ui=read('pages/ConversationInput');
  const summary=ui.includes('  private checkInput(')?ui.slice(ui.indexOf('  private checkInput('),ui.indexOf('  @State following:')):'';
  const method=summary+ui.slice(ui.indexOf('  private async submitEditor('),ui.indexOf('  @Builder',ui.indexOf('  private async submitEditor(')));
  return runInContext(stripTypeScriptTypes('class Host { '+method+' }\n({Host,OfflineArchive,OnlineReader,DraftTransfer,GatewayHttp})'),env);
}
async function measure(code,variant,delay,iteration,lost=false){
  const sql=new DatabaseSync(':memory:');
  const frames=[],result={run,op:randomUUID(),variant,delay,iteration,lost,frames,posts:0};
  let start=0;
  const elapsed=()=>performance.now()-start;
  try{
    const db={async run(s,v=[]){sql.prepare(s).run(...v);},async rows(s,v=[]){return sql.prepare(s).all(...v).map(Object.values);}};
    const archive=new code.OfflineArchive(db);
    await archive.init();
    const owner=await archive.bind(base,'fixture',auth.sessionSync.gatewayId,auth.sessionSync.identity);
    code.GatewayHttp.prototype.json=async(origin,path,cookie,raw,headers)=>{
      assert.equal(origin,base);assert.equal(cookie,'fixture');
      const route=path==='/api/auth'?'auth':path.includes('/sync?')?'recent':path.includes('/delivery?')?(raw?'post':'lookup'):'catalog';
      const frame={route,start:elapsed()};
      if(start){frames.push(frame);if(delay)await pause(delay);}
      frame.end=elapsed();
      if(raw){
        result.posts++;
        const body=JSON.parse(raw);
        assert.equal(route,'post');assert.equal(body.text,'fixture');assert.equal(body.sessionId,id);
        assert.equal(headers['X-CSRF-Token'],auth.csrf);
        if(lost)throw Error('lost');
        return {id:body.id,status:'accepted'};
      }
      return structuredClone({auth,catalog,recent:page,lookup:{deliveryVersion:1,account,status:'notFound',ready:true}}[route]);
    };
    const reader=new code.OnlineReader(archive,owner,base,()=>true);
    const proof=await reader.recent(session);
    assert(proof?.canCompose && proof.modes.includes('send'),'reader unavailable');
    const transfer=new code.DraftTransfer(base,reader,()=>true),draft=await transfer.open(archive,owner,proof);
    draft.fields.text='fixture';await draft.store();
    const host=Object.assign(new code.Host(),{transferDraft:transfer,editingDraft:draft,openingDraft:false,active:true,
      current:()=>proof,workspaceCurrent:()=>true,flushEditor:async()=>{await draft.store();return true;},
      showPending(){result.pending=elapsed();},update(){},refresh(){},toast(){result.rejected=true;},
      completed(text){result.notice=elapsed();result.unknown=text.includes('待确认');}});
    Object.defineProperty(host,'submitStatus',{set(text){if(text && result.feedback===undefined)result.feedback=elapsed();}});
    Object.defineProperty(host,'checkingPreview',{set(text){if(text)result.local=elapsed();}});
    start=performance.now();
    await Promise.all([host.submitEditor('send'),host.submitEditor('send')]);
    result.end=elapsed();
    result.success=!result.rejected&&result.posts===1&&result.unknown===lost&&frames.at(-1)?.route==='post';
    return result;
  }finally{sql.close();}
}
(async()=>{
  const versions=[load(process.argv[2]),load('.')],count=Number(process.argv[3]||20);
  assert(Number.isInteger(count)&&count>=1&&count<=50);
  for(const code of versions)assert((await measure(code,0,0,-1)).success,'preflight failed');
  for(const delay of [30,200,0]){
    for(let n=0;n<count;n++)for(const i of [n%2,1-n%2]){
      const sample=await measure(versions[i],i,delay,n,delay===0);
      console.log(JSON.stringify(sample));
      if(!sample.success)process.exitCode=1;
    }
  }
})().catch(e=>{console.error(e.name,e.message);process.exitCode=1;});
