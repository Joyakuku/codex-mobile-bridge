'use strict';
// The child owns both Unix endpoints. Nothing from the wire is printed.
const {spawn} = require('node:child_process');
const {randomUUID, createHash} = require('node:crypto');
const {join} = require('node:path');
const {createInterface} = require('node:readline');
const {DatabaseSync} = require('node:sqlite');
const {once} = require('node:events');
const assert = require('node:assert/strict');
const {load, base} = require('./reader.cjs');
const now = () => Number(process.hrtime.bigint() / 1000n);
const digest = text => createHash('sha256').update(text).digest('hex');
const run = randomUUID();

async function trial(rpc, lost, iteration, result) {
  const {id,sync} = await rpc({begin:true});
  const session = JSON.stringify(['codex','local',id]);
  const code = load('.');
  const sql = new DatabaseSync(':memory:');
  const db = {
    async run(s,v=[]) { sql.prepare(s).run(...v); },
    async rows(s,v=[]) { return sql.prepare(s).all(...v).map(Object.values); }
  };
  try {
    const archive = new code.OfflineArchive(db);
    await archive.init();
    const owner = await archive.bind(base,'fixture',sync.gatewayId,sync.identity);
    const reader = new code.OnlineReader(archive,owner,base,()=>true);
    const message = '测试 🪐 '+iteration, next = '下一条 📌';
    const {frames,marks} = result;
    let phase = 'open', draft, transfer, pending, notice;
    code.GatewayHttp.begin = () => ({mark(name){marks[name]=now();}});
    code.GatewayHttp.prototype.json = async (origin,path,cookie,raw,headers) => {
      assert.equal(origin,base);
      assert.equal(cookie,'fixture');
      const body = raw ? JSON.parse(raw) : undefined;
      if(body){
        result.posts++;
        assert.equal(phase,'submit');
        assert.equal(body.text,message);
        assert.equal(body.sessionId,id);
        assert.equal(draft.pending()[0].state,'checking');
        assert.equal(draft.pending()[0].id,body.id);
        assert.equal(pending,message);
      }
      const before=now();
      const {frame,data}=await rpc({path,body,csrf:headers?.['X-CSRF-Token']});
      frames.push({...frame,phase,before,after:now()});
      if(body){
        draft.fields.text=next;
        await draft.store();
      }
      if(body && lost)throw Error('simulated response loss');
      return data;
    };
    const proof=await reader.recent(session);
    assert(proof?.canCompose && proof.modes.includes('send'));
    async function open(){
      transfer=new code.DraftTransfer(base,reader,()=>true);
      draft=await transfer.open(archive,owner,proof);
    }
    await open();
    draft.fields.text=message;
    await draft.store();
    const host=Object.assign(new code.Host(),{transferDraft:transfer,editingDraft:draft,openingDraft:false,active:true,
      current:()=>proof,workspaceCurrent:()=>true,flushEditor:async()=>{await draft.store();return true;},
      showPending(_,text){pending=text;},update(){},refresh(){},toast(){result.blocked=true;},
      completed(text){notice=text;marks.notice=now();}});
    phase='submit';
    marks.click=now();
    await Promise.all([host.submitEditor('send'),host.submitEditor('send')]);
    assert.equal(notice,lost?'发送结果待确认，请查看会话记录':'电脑已受理');
    assert.equal(result.posts,1);
    assert.equal(Boolean(marks.receipt),!lost);
    phase='reopen';
    await open();
    assert.equal(draft.fields.text,next);
    if(lost){
      assert.equal(draft.pending().length,1);
      assert.equal(draft.pending()[0].body.text,message);
      assert.equal(draft.pending()[0].state,'checking');
      phase='check';
      marks.check=now();
      assert.equal(await transfer.submit('check'),'submitted');
      marks.checked=now();
      assert.equal(frames.filter(f=>f.phase==='check' && f.route==='lookup').length,1);
      phase='reopen';
      await open();
    }
    assert.equal(draft.pending().length,0);
    assert.equal(draft.fields.text,next);
    await transfer.release();
    let previous=proof;
    for(const final of [false,true]){
      phase=final?'final':'first';
      const {emitted,applied,text}=await rpc({final});
      marks[phase+'Emitted']=emitted;
      marks[phase+'Applied']=applied;
      previous=await reader.refresh(previous);
      const page=previous?.page;
      assert(page);
      const window=new code.ReadingWindow(page,new code.ReadingRoute('recent',session));
      window.rows();
      marks[phase+'Window']=now();
      const users=page.rows.filter(row=>row.role==='user');
      assert.equal(users.length,1);
      assert.equal(users[0].text,message);
      const answers=page.rows.filter(row=>row.role==='assistant');
      assert.equal(answers.length,1);
      const [answer]=answers;
      assert(!answer.truncated && answer.text===text && (final ? digest(answer.answer)===digest(text) : !answer.answer));
      result[phase+'Points']=Array.from(text).length;
    }
    assert.equal(result.posts,1);
    assert((await rpc({finish:true})).done);
    const low=Math.max(...frames.map(f=>f.end-f.after-1));
    const high=Math.min(...frames.map(f=>f.start-f.before+1));
    result.offsetUs=[low,high];
    assert(low<=0 && high>=0);
    result.ok=true;
  } finally { sql.close(); }
}

async function main(){
  const count=Number(process.argv[2]||10);
  assert(Number.isInteger(count) && count>=1 && count<=50);
  const child=spawn(process.env.PYTHON||'python3',['-B',join(__dirname,'delivery.py')],{stdio:['pipe','pipe','inherit']});
  const closed=once(child,'close');
  const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]();
  async function rpc(request){
    child.stdin.write(JSON.stringify(request)+'\n');
    const line=await lines.next();
    assert(!line.done);
    return JSON.parse(line.value);
  }
  try {
    for(let i=0;i<count;i++)for(const lost of [!!(i%2),!(i%2)]){
      const result={run,op:randomUUID(),iteration:i,lost,posts:0,ok:false,frames:[],marks:{}};
      try { await trial(rpc,lost,i,result); }
      finally { console.log(JSON.stringify(result)); }
    }
  } finally {
    child.stdin.end();
    const [status]=await closed;
    assert.equal(status,0);
  }
}
main().catch(error=>{
  console.error(error.name, String(error.stack).match(/delivery\.cjs:\d+/g));
  process.exitCode=1;
});
