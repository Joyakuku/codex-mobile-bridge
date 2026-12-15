'use strict';
const {Readable}=require('node:stream');
function electronFetch(net,validate){
  // net.fetch cancels manual redirects instead of returning their Location.
  // net.request lets us inspect each hop before following it, with system proxy support.
  return (url,{signal,headers})=>new Promise((resolve,reject)=>{
    const request=net.request({url:validate(url),redirect:'manual',credentials:'omit',useSessionCookies:false});
    let redirects=0;
    const abort=()=>{reject(signal.reason);request.abort();};
    request.on('error',reject);
    request.on('close',()=>signal.removeEventListener('abort',abort));
    request.on('redirect',(_status,_method,next)=>{
      try{validate(next);if(++redirects>5)throw Error('官方下载跳转次数过多。');request.followRedirect();}
      catch(error){reject(error);request.abort();}
    });
    request.on('response',response=>{
      resolve({ok:response.statusCode>=200&&response.statusCode<300,status:response.statusCode,body:Readable.toWeb(response)});
    });
    for(const [name,value] of Object.entries(headers))request.setHeader(name,value);
    signal.addEventListener('abort',abort,{once:true});
    if(signal.aborted)abort();else request.end();
  });
}
module.exports={electronFetch};
