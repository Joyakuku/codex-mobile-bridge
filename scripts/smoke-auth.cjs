'use strict';
// Check that legacy settings cannot re-enable old entry points in a packaged worker.
const assert=require('node:assert/strict'),fs=require('node:fs/promises'),path=require('node:path');
const {runWorker}=require('../desktop/shared/controller.cjs');
const root=path.resolve(__dirname,'..');
async function main(){
  const executable=process.argv[2]||path.join(root,'dist/desktop',process.platform==='darwin'?
    `${process.arch==='x64'?'mac':'mac-'+process.arch}/Codex Mobile Bridge.app/Contents/Resources/gateway/codex-mobile-gateway`:
    'win-unpacked/resources/gateway/codex-mobile-gateway.exe');
  await fs.mkdir(path.join(root,'.tmp'),{recursive:true});
  const dataDir=await fs.mkdtemp(path.join(root,'.tmp','auth-中文 '));
  const worker=(action,payload)=>runWorker({executable,dataDir},action,payload);
  try{
    await fs.writeFile(path.join(dataDir,'desktop.json'),JSON.stringify({
      codexHome:dataDir,autoStart:false,lan:true,tunnel:true,connections:[{enabled:true}]
    }));
    const state=await worker('snapshot');
    assert.equal(state.runtime.running,false);
    assert.deepEqual(state.auth,{mode:'tailscale'});
    assert.deepEqual(state.urls,[]);
    assert.deepEqual(state.notificationUrls,[]);
    for(const key of ['lan','tunnel','connections'])assert.equal(Object.hasOwn(state.preferences,key),false);
    const saved=await worker('save',state);
    assert.deepEqual(saved.auth,state.auth);
    const persisted=JSON.parse(await fs.readFile(path.join(dataDir,'desktop.json'),'utf8'));
    for(const key of ['lan','tunnel','connections'])assert.equal(Object.hasOwn(persisted,key),false);
    console.log('PASS: packaged private settings, no legacy login or network entry');
  }finally{
    await fs.rm(dataDir,{recursive:true,force:true,maxRetries:20,retryDelay:100});
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
