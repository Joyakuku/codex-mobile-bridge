package io.github.try2love.codexbridge;

import android.content.Intent;
import android.net.ConnectivityManager;
import android.net.LinkAddress;
import android.net.LinkProperties;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import androidx.webkit.ProxyConfig;
import androidx.webkit.ProxyController;
import androidx.webkit.WebViewFeature;
import java.net.InetSocketAddress;
import java.net.Proxy;
import java.util.Arrays;

final class PrivateNetwork {
    private static native int start(String spec, byte[] key);
    private static native void stop();
    private static native String status(int login);
    private static volatile int port;
    private static volatile String active="";
    private String route="";
    static boolean selected(String base){return port!=0&&active.equals(base);}
    private static String snapshot(MainActivity owner){
        ConnectivityManager manager=owner.getSystemService(ConnectivityManager.class);
        android.net.Network network=manager.getActiveNetwork();
        if(network==null)return "";
        LinkProperties link=manager.getLinkProperties(network);
        if(link==null||link.getInterfaceName()==null)return "";
        java.util.List<String> addresses=new java.util.ArrayList<>();
        for(LinkAddress address:link.getLinkAddresses())addresses.add(address.toString());
        java.util.Collections.sort(addresses);
        StringBuilder value=new StringBuilder().append(network.getNetworkHandle()).append('|').append(link.getInterfaceName());
        for(String address:addresses)value.append('|').append(address);
        return value.toString();
    }
    boolean needsOpen(MainActivity owner,String base){
        if(busy)return false;
        String current=snapshot(owner);
        if(current.isEmpty()){if(port!=0)close();return false;}
        return !selected(base)||!current.equals(route)||!status(0).equals("ready:"+port);
    }
    private final Handler ui=new Handler(Looper.getMainLooper());
    private int generation;
    boolean busy,authorizing;
    private boolean loaded;
    static Proxy proxy() throws java.io.IOException {
        int current=port;
        if(current==0)throw new java.io.IOException("请先连接 Tailscale 私网");
        return new Proxy(Proxy.Type.HTTP,new InetSocketAddress("127.0.0.1",current));
    }
    void close(){
        boolean published=port!=0;
        generation++;busy=false;authorizing=false;port=0;active="";route="";
        if(published)MonitorService.refresh();
        if(loaded)stop();
    }
    void open(MainActivity owner,String base,Runnable ready){
        if(selected(base)&&!needsOpen(owner,base)&&selected(base)&&owner.offlineForeground()&&owner.hasWindowFocus()){
            ready.run();return;
        }
        close();
        int ticket=generation;
        busy=true;
        try{
            if(!GatewayURL.allowed(base)||!WebViewFeature.isFeatureSupported(WebViewFeature.PROXY_OVERRIDE))
                throw new IllegalStateException();
            System.loadLibrary("bridge_tsnet");loaded=true;
            ui.post(new Runnable(){
                final long deadline=android.os.SystemClock.elapsedRealtime()+300000;
                boolean started;
                public void run(){
                    if(ticket!=generation||owner.isDestroyed())return;
                    try{
                        if(android.os.SystemClock.elapsedRealtime()>=deadline)throw new IllegalStateException();
                        String phase=status(0);
                        if(!started&&!phase.equals("closing")){
                            route=snapshot(owner);
                            if(route.isEmpty())throw new IllegalStateException();
                            String spec=owner.getNoBackupFilesDir().getAbsolutePath()+"|"+Uri.parse(base).getHost()+route.substring(route.indexOf('|'));
                            byte[] secret=new CloudNative(owner).secret();
                            try{started=start(spec,secret)==1;}finally{Arrays.fill(secret,(byte)0);}
                            if(!started)throw new IllegalStateException();
                        }else if(started&&owner.hasWindowFocus()&&!route.equals(snapshot(owner))){
                            stop();started=false;authorizing=false;
                        }else if(phase.equals("login")&&!authorizing){
                            String link=status(1);
                            if(!link.startsWith("https://login.tailscale.com/"))throw new IllegalStateException();
                            authorizing=true;owner.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(link)));
                        }else if(phase.startsWith("ready:")&&owner.hasWindowFocus()){
                            int selected=Integer.parseInt(phase.substring(6));
                            if(selected<1024||selected>65535)throw new IllegalStateException();
                            ProxyConfig config=new ProxyConfig.Builder().addProxyRule("http://127.0.0.1:"+selected).build();
                            Runnable timeout=()->{
                                if(ticket!=generation||!busy)return;
                                close();owner.message("私网代理设置超时，请重新连接");
                            };
                            ui.postDelayed(timeout,Math.min(8000,deadline-android.os.SystemClock.elapsedRealtime()));
                            ProxyController.getInstance().setProxyOverride(config,ui::post,()->{
                                if(generation!=ticket)return;
                                ui.removeCallbacks(timeout);
                                if(owner.isDestroyed()||android.os.SystemClock.elapsedRealtime()>=deadline){close();return;}
                                if(!owner.offlineForeground()||!owner.hasWindowFocus()||!route.equals(snapshot(owner))){
                                    ui.postDelayed(this,200);return;
                                }
                                busy=false;authorizing=false;active=base;port=selected;
                                MonitorService.refresh();ready.run();
                            });
                            return;
                        }else if(!phase.matches("starting|login|closing|dialing|ready:[0-9]+"))throw new IllegalStateException();
                        ui.postDelayed(this,400);
                    }catch(Exception|LinkageError error){close();owner.message("私网连接失败，请检查节点授权和网络");}
                }
            });
        }catch(Exception|LinkageError error){close();owner.message("无法启动内嵌 Tailscale，请检查 WebView 和网络");}
    }
}
