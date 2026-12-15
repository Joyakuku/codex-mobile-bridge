package io.github.try2love.codexbridge;

import java.io.IOException;

/** Retired cloud entries cannot authorize a download or reuse a gateway login. */
public final class CloudDownloadTests {
 static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
 public static void main(String[] args)throws Exception {
  String legacy="https://cloud.example/d/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  String current="__Host-bridge_web_client=signed";
  check("__Host-bridge_web_client=; Path=/; Max-Age=0; Secure".equals(ArtifactDownload.expiredCloudCookie("https://cloud.example",current,current)),"expire only a selected host-only root cookie");
  check(ArtifactDownload.expiredCloudCookie("https://cloud.example",current,"__Host-bridge_web_client=new-account").isEmpty(),"late removal preserves a replacement account");
  check(ArtifactDownload.expiredCloudCookie(legacy,current,current).isEmpty(),"removing a legacy pairing does not expire the origin's web session");
  check(ArtifactDownload.cloudCookie("bridge_dev_web_client=dev; codex_mobile_session=paired","https://cloud.example").isEmpty(),"no local or pairing cookies for old cloud URLs");
  String fragment="/#cmb-cloud=abcdef0123456789abcdef0123456789";
  String desktop="https://desktop.example.ts.net";
  check(desktop.equals(GatewayURL.targetBase(desktop+":443/?client=codex")),"canonical private gateway");
  for(String base:new String[]{"http://127.0.0.1:1234","https://cloud.example",legacy,desktop+":8443",desktop+"/d/legacy"}){
   check(!GatewayURL.allowed(base),"unsupported origin accepted");
   try{GatewayURL.targetBase(base+fragment);throw new AssertionError("legacy gateway accepted");}catch(Exception expected){}
  }
  for(String entry:new String[]{"http://127.0.0.1:1234"+fragment,"http://127.0.0.1:1234/#cmb-cloud=bad",desktop+fragment,legacy+fragment}){
   try{new CloudDownloadGrant(entry);throw new AssertionError("retired cloud grant accepted");}catch(IOException expected){}
  }
  System.out.println("Private gateway and legacy credential isolation checks passed");
 }
}
