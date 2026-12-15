package io.github.try2love.codexbridge;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.AtomicFile;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.Arrays;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import org.json.JSONObject;

/** Loaded only after explicit cloud enrollment or opening an enrolled account. */
final class CloudNative {
    static void networkChanged(){}
    static String diagnostics(){return "[]";}
    static void call(Context context,JSONObject command,java.util.function.Consumer<JSONObject> done,java.util.function.Consumer<String> failed){
        failed.accept("仅支持 Tailscale 私网");
    }
    private static final String ALIAS="cmb-tsnet-key-v1";
    private final AtomicFile file;

    private final SecretKey key;
    CloudNative(Context context) throws Exception {
        file=new AtomicFile(new File(context.getNoBackupFilesDir(),"tsnet-key-v1"));
        KeyStore keys=KeyStore.getInstance("AndroidKeyStore");keys.load(null);
        SecretKey prior=(SecretKey)keys.getKey(ALIAS,null);
        if(prior==null){
            if(file.getBaseFile().exists())throw new IllegalStateException("私网密钥不可用");
            KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
            g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
            prior=g.generateKey();
        }
        key=prior;
    }
    private boolean saveState(byte[] value){
        FileOutputStream out=null;
        try{
            Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,key);
            byte[] iv=c.getIV();if(iv.length!=12)return false;
            out=file.startWrite();out.write(iv);out.write(c.doFinal(value));file.finishWrite(out);return true;
        }catch(Exception e){if(out!=null)file.failWrite(out);return false;}
        finally{Arrays.fill(value,(byte)0);}
    }
    byte[] secret()throws Exception{
        byte[] state=new byte[0];
        if(file.getBaseFile().exists()){
            byte[] sealed=file.readFully();
            Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,sealed,0,12));
            state=c.doFinal(sealed,12,sealed.length-12);
        }
        if(state.length==32)return state;
        if(file.getBaseFile().exists())throw new IllegalStateException();
        byte[] value=new byte[32];new java.security.SecureRandom().nextBytes(value);
        if(!saveState(value.clone()))throw new IllegalStateException();
        return value;
    }
}
