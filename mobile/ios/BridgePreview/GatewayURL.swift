import Foundation

enum GatewayURL {
    static func origin(_ input: String) throws -> String {
        guard let c = URLComponents(string: input.trimmingCharacters(in: .whitespacesAndNewlines)),
              let host = c.host, !host.isEmpty, let scheme = c.scheme?.lowercased(), c.user == nil, c.password == nil,
              c.query == nil, c.percentEncodedPath.isEmpty || c.percentEncodedPath == "/", c.port == nil || c.port == 443,
              scheme == "https", host.lowercased().range(of: "^[a-z0-9-]+\\.[a-z0-9-]+\\.ts\\.net$", options: .regularExpression) != nil else { throw InvalidURL() }
        return "https://" + host.lowercased()
    }
    static func local(_ host: String) -> Bool {
        if host.lowercased() == "localhost" || host == "::1" || host == "[::1]" { return true }
        let parts = host.split(separator: ".").map(String.init)
        let n = parts.compactMap(Int.init)
        guard n.count == 4, zip(parts,n).allSatisfy({ $0.0 == String($0.1) && (0...255).contains($0.1) }) else { return false }
        return n[0] == 10 || n[0] == 127 || (n[0] == 192 && n[1] == 168) || (n[0] == 172 && (16...31).contains(n[1]))
    }
    static func connection(_ input: String) throws -> URL {
        let base = try origin(input), fragment = URLComponents(string: input.trimmingCharacters(in: .whitespacesAndNewlines))?.percentEncodedFragment
        guard fragment == nil, let url = URL(string: base + "/") else { throw InvalidURL() }
        return url
    }
    static func httpOrigin(_ base: String) -> String {
        guard var c = URLComponents(string: base) else { return "" }; c.path = ""; c.query = nil; c.fragment = nil; return c.string ?? ""
    }
    static func cookiePath(_ base: String) -> String { String(base.dropFirst(httpOrigin(base).count)) + "/" }
    static func apiPath(_ url: URL, _ base: String) -> String {
        let path = URLComponents(url: url, resolvingAgainstBaseURL: false)?.percentEncodedPath ?? "", prefix = cookiePath(base)
        return path.hasPrefix(prefix) ? "/" + path.dropFirst(prefix.count) : ""
    }
    static func same(_ url: URL, _ origin: String) -> Bool {
        guard let c = URLComponents(url: url, resolvingAgainstBaseURL: false), c.user == nil, c.password == nil else { return false }
        return httpOrigin(url.absoluteString) == httpOrigin(origin) && c.percentEncodedPath.hasPrefix(cookiePath(origin)) && !c.percentEncodedPath.contains("%") && !c.percentEncodedPath.contains("/../")
    }
    static func chat(_ origin: String, thread: String, host: String) throws -> URL {
        let desktop = host.range(of: "^desktop:(claude|deepseek)(:[0-9a-f]{32})?$", options: .regularExpression) != nil || host == "desktop:zcode" || host == "desktop:antigravity"
        guard !thread.isEmpty, thread.utf16.count <= 512, host.utf16.count <= 256,
              !(thread + host).unicodeScalars.contains(where: { $0.value < 32 || $0.value == 127 }),
              desktop || (!host.hasPrefix("desktop:") && UUID(uuidString: thread) != nil) else { throw InvalidURL() }
        // Encode each field once; tilde remains the fragment delimiter only.
        let identifier = desktop ? thread.addingPercentEncoding(withAllowedCharacters: CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._"))! : thread
        return URL(string: origin + "/#" + identifier + "~" + (host.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "local"))!
    }
    struct InvalidURL: LocalizedError { var errorDescription: String? { "请填写 Tailscale 私网 HTTPS 根地址。" } }
}
