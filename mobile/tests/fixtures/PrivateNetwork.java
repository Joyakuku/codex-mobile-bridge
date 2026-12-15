package io.github.try2love.codexbridge;

import java.io.IOException;
import java.net.*;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/** JVM-only replacement for Android JNI. Each suite runs in its own JVM. */
public final class PrivateNetwork {
    static final Set<String> selectedOrigins = ConcurrentHashMap.newKeySet();
    private static final Map<String,Integer> ports = new ConcurrentHashMap<>();
    static boolean selected(String origin) { return selectedOrigins.contains(origin); }
    static Proxy proxy() { return Proxy.NO_PROXY; }

    /** Keep production address validation and route only registered hosts to the test server. */
    public static synchronized String register(int port) {
        if (ports.isEmpty()) {
            URL.setURLStreamHandlerFactory(protocol -> "https".equals(protocol) ? new URLStreamHandler() {
                protected URLConnection openConnection(URL url) throws IOException {
                    Integer target = ports.get(url.getAuthority());
                    if (target == null) throw new IOException("Unexpected fixture origin");
                    return new URL("http", "127.0.0.1", target, url.getFile()).openConnection(Proxy.NO_PROXY);
                }
                protected URLConnection openConnection(URL url, Proxy proxy) throws IOException {
                    return openConnection(url);
                }
            } : null);
        }
        String host = "desktop-" + port + ".example.ts.net";
        ports.put(host, port);
        selectedOrigins.add("https://" + host);
        return "https://" + host;
    }
}
