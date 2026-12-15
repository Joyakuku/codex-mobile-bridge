'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {stripTypeScriptTypes} = require('node:module');
const {readFileSync} = require('node:fs');
const {runInNewContext} = require('node:vm');
const read = name => readFileSync('mobile/harmony/entry/src/main/ets/' + name + '.ets','utf8')
  .replace(/^import .*;$/gm, '').replaceAll('export ', '');
const online = read('services/OnlineReader');
const code = [read('services/ArchiveReader'), online.slice(0,online.indexOf('const pageRows')),
  read('services/SessionFrames'), read('services/WorkspaceCatalog'), read('services/DirectoryFeed'),
  read('pages/ReadingPage').split('@Component')[0],
  read('services/ProjectTools').split('class ProjectDownload')[0],
  read('pages/ReadingDocument').split('@Component')[0]].join('\n');
const {ReadingRow, ReadingSource, WorkspaceCatalog, DirectoryFeed, DocumentLines, documentPath} =
  runInNewContext(stripTypeScriptTypes(code) +
    '\n({ReadingRow,ReadingSource,WorkspaceCatalog,DirectoryFeed,DocumentLines,documentPath})', {clearTimeout,setTimeout});
const row = (text,extra={}) => new ReadingRow({key:'reply',turnId:'live',role:'assistant',turnStatus:'inProgress',text,...extra});
const answer = '第一句立刻出现。这里有一组👨‍👩‍👦和中文，下面还有一些要逐步显示的内容。'.repeat(5);

test('A07 reveal is monotone, bounded and keeps the full source for actions',()=>{
  const item=row(answer);
  item.startReveal();
  let prior='', frames=0;
  while(item.reveal>=0) {
    const current=item.revealFrame().at(-1).text;
    assert.ok(current.startsWith(prior) && current.length>prior.length && answer.startsWith(current));
    assert.ok(current.isWellFormed() && !current.endsWith('\u200d'));
    assert.equal(item.text,answer);
    prior=current; assert.ok(++frames<40);
  }
  assert.equal(prior,answer); assert.ok(frames>1);
});
test('A07 structure, history, replacement and non-answer rows never replay',()=>{
  for(const text of ['[文档](docs/read.md)','~~~js\nconst x=3;\n~~~','|A|B|\n|---|---|\n|1|2|','$$\nx^2=y\n$$']) {
    const item=row(text); item.startReveal(); assert.deepEqual(item.revealFrame(),item.presentation()); assert.equal(item.reveal,-1);
  }
  for(const flags of [{turnId:'history'},{role:'user'},{turnStatus:'failed'},{truncated:true},{interaction:'response'}]) {
    const item=row(answer,flags); item.startReveal(); assert.equal(item.reveal,-1);
  }
  const old=row(answer); old.startReveal(); old.revealFrame();
  const appended=row(answer+'继续追加。'); appended.startReveal(old); assert.equal(appended.reveal,old.reveal);
  const edited=row('换一段内容。'+answer); edited.startReveal(old); assert.equal(edited.reveal,-1);
  const source=new ReadingSource();
  source.update([old]); source.update([edited],true,false); assert.equal(edited.reveal,-1);
  source.update([row(edited.text)],true,true); assert.equal(source.getData(0).reveal,-1);
});
test('A10 document links resolve within the authorized project and preserve line mode',()=>{
  const page=new DocumentLines('first\nsecond',2,'Note.MD','docs/Note.MD');
  assert.ok(page.markdown && !page.rendered && page.parts[page.start].highlight);
  assert.ok(new DocumentLines('title',0,'a.md','a.md').rendered);
  assert.equal(documentPath(page.path,'../a%20b.md#L12'),'a b.md');
  assert.equal(documentPath(page.path,'./pic.png'),'docs/pic.png');
  for(const bad of ['../../out.md','/root.md','file:///a.md','https://outside/a.md','%2e%2e/a.md',
    '%252e%252e/a.md','//outside/file.md','../a.exe','a.md?t=1','a%00.md','a\\b.md']) {
    assert.equal(documentPath(page.path,bad),'',bad);
  }
  assert.equal(documentPath('', 'README.md'),'');
});
const ids=[1,2,3].map(n=>'00000000-0000-4000-8000-00000000000'+n);
const catalog = () => ({host:'local',entry:'codex',connected:true,offset:0,
  sessions:ids.map((id,i)=>({id,host:'local',title:'task'+i,cwd:'/demo'}))});
test('A02 folded groups aggregate live activity, clear stale marks, retain filters',()=>{
  const model=new WorkspaceCatalog(), data=catalog(); model.replace(data);
  model.updateActivity('local',ids,ids.map((id,i)=>({id,host:'local',status:'active',awaitingResponse:i===1,connected:i!==2})));
  const list=()=>model.rows('',false,'');
  model.toggle(list()[0].key); assert.equal(list().length,1);
  assert.equal(list()[0].running,1); assert.equal(list()[0].awaiting,1);
  assert.equal(model.rows('task1',false,'')[1].awaiting,1);
  model.replace(data); assert.equal(list()[0].running,1);
  model.replace({...data,connected:false}); assert.equal(list()[0].running+list()[0].awaiting,0);
  model.updateActivity('local',ids,[{id:ids[1],host:'elsewhere',connected:true,status:'active'}]);
  assert.equal(list()[0].running,0);
});
test('A02 one visible SSE feed coalesces invalidations and ignores cancelled replies',async t=>{
  const model=new WorkspaceCatalog(), data=catalog(); model.replace(data);
  let push, finish, subscriptions=0, lists=0, reads=0, stops=0, paints=0;
  const reader={projectReader(){return this;},cancel(){stops++;},async directory(){lists++;return data;},
    watchDirectory(entry,specs,receive,bind){
      subscriptions++; assert.equal(entry,'codex'); assert.equal(specs.length,2);
      push=()=>receive(new TextEncoder().encode('data: {"changed":[0,1],"unavailable":[]}\n\n').buffer);
      bind(async()=>{reads++;return new Promise(resolve=>{finish=resolve;});});
      return new Promise(()=>{});
    }};
  const feed=new DirectoryFeed(model,()=>paints++,fresh=>model.replace(fresh),()=>assert.fail('unexpected rejection'));
  t.after(()=>feed.stop()); feed.open(reader,data); feed.open(reader,data); push(); push();
  await new Promise(resolve=>setTimeout(resolve,150));
  assert.deepEqual([subscriptions,lists,reads],[1,1,1]);
  feed.stop(); finish([{id:ids[0],host:'local',connected:true,status:'active'}]); await new Promise(setImmediate);
  assert.equal(stops,2);assert.equal(paints,0);assert.equal(model.rows('',false,'')[1].running,0);
});

test('A04 session actions keep open contours and theme-specific contrast',()=>{
  const root='mobile/harmony/entry/src/main/resources/';
  const menu=read('pages/SessionMenu');
  assert.doesNotMatch(menu,/Image\(icon\).*\.fillColor\(/);
  const icons=new Set(Array.from(menu.matchAll(/app\.media\.(menu_\w+)/g),match=>match[1]));
  assert.equal(icons.size,9);
  for(const theme of ['base','dark']){
    const colors=JSON.parse(readFileSync(root+theme+'/element/color.json','utf8')).color;
    for(const icon of icons){
      const svg=readFileSync(root+theme+'/media/'+icon+'.svg','utf8');
      const name=icon==='menu_delete'?'danger':'ink';
      assert.match(svg,/fill="none"/);
      assert.ok(svg.includes('stroke="'+colors.find(row=>row.name===name).value+'"'));
    }
  }
});
