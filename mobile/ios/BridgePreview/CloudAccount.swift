import Foundation
import Security
import UIKit

enum CloudDiagnostics {
    static let enabled = false
    static func record(_ stage: String, _ state: String, started: Date? = nil) {}
    static func text() -> String { "" }
}
enum MobileCloud {
    static func networkChanged() {}
    static func run(_ input: [String: Any], _ done: @escaping (Result<[String: Any], Error>) -> Void) {
        done(.failure(CloudFailure("仅支持 Tailscale 私网")))
    }
}

// The stable archive identity comes from the verified account and desktop key in
// Rust. The loopback capability authorizes only this native view's API traffic.
struct CloudConnection {
    let profile: String
    let binding: String
    let name: String
    let entry: URL
    let origin: String
    let archiveOrigin: String
    let authority: String
    static func isArchiveOrigin(_ address: String) -> Bool {
        address.range(of: "^https://[a-f0-9]{64}\\.cloud\\.codexbridge\\.invalid$", options: .regularExpression) != nil
    }
    init?(value: [String: Any], profile: String, binding: String, name: String) {
        guard let entry = (value["entry"] as? String).flatMap(URL.init(string:)),
              entry.scheme == "http", entry.host == "127.0.0.1", entry.port != nil,
              entry.path == "/", entry.query == nil, entry.user == nil, entry.password == nil,
              let fragment = entry.fragment,
              fragment.range(of: "^cmb-cloud=[a-f0-9]{32}$", options: .regularExpression) != nil,
              let archive = value["archiveOrigin"] as? String, Self.isArchiveOrigin(archive)
        else { return nil }
        self.profile = profile; self.binding = binding; self.name = value["name"] as? String ?? name
        self.entry = entry; self.origin = GatewayURL.httpOrigin(entry.absoluteString)
        self.archiveOrigin = archive; self.authority = String(fragment.dropFirst("cmb-cloud=".count))
    }
    func target(thread: String?, host: String = "local", provider: String? = nil) throws -> URL {
        var target = URLComponents(url: entry, resolvingAgainstBaseURL: false)!
        if let thread {
            let chat = try GatewayURL.chat(origin, thread: thread, host: host)
            let fragment = URLComponents(url: chat, resolvingAgainstBaseURL: false)!.percentEncodedFragment!
            let encoded = fragment.addingPercentEncoding(withAllowedCharacters: .alphanumerics)!
            target.percentEncodedFragment = "cmb-cloud=" + authority + "&chat=" + encoded
        } else if let provider, ["codex", "claude", "deepseek", "zcode", "antigravity"].contains(provider) {
            target.queryItems = [URLQueryItem(name: "client", value: provider)]
        }
        return target.url!
    }
    func headers(for target: URL) -> [String: String]? {
        guard GatewayURL.same(target, origin), target.fragment == nil,
              GatewayURL.apiPath(target, origin).hasPrefix("/api/") else { return nil }
        return ["X-CMB-Cloud-View": authority]
    }
    var credential: HTTPCookie? {
        HTTPCookie(properties: [.name: "cmb_cloud_view", .value: authority,
            .domain: URL(string: archiveOrigin)!.host!, .path: "/"])
    }
}

final class CloudLoginForm: UIViewController {
    private let type = UISegmentedControl(items: [MobileStrings.text("官方云服务"), MobileStrings.text("自建云服务")])
    private let server = UITextField(), login = UITextField(), password = UITextField()
    private var serverRow: UIStackView?
    private var customOrigin = ""
    var profile: [String: Any]?
    var submit: (([String: Any]) -> Void)?
    override func viewDidLoad() {
        super.viewDidLoad(); title = MobileStrings.text("登录云账号"); view.backgroundColor = .systemBackground
        navigationItem.leftBarButtonItem = UIBarButtonItem(title: MobileStrings.text("取消"), style: .plain, target: self, action: #selector(cancel))
        navigationItem.rightBarButtonItem = UIBarButtonItem(title: MobileStrings.text("登录"), style: .done, target: self, action: #selector(send))
        let scroll = UIScrollView(); scroll.keyboardDismissMode = .interactive
        scroll.translatesAutoresizingMaskIntoConstraints = false; view.addSubview(scroll)
        let serverRow = fieldRow(server, title: "服务器地址"); self.serverRow = serverRow
        let stack = UIStackView(arrangedSubviews: [type, serverRow, fieldRow(login, title: "账号"), fieldRow(password, title: "密码")])
        stack.axis = .vertical; stack.spacing = 20; stack.translatesAutoresizingMaskIntoConstraints = false; scroll.addSubview(stack)
        NSLayoutConstraint.activate([scroll.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scroll.bottomAnchor.constraint(equalTo: view.keyboardLayoutGuide.topAnchor),
            scroll.leadingAnchor.constraint(equalTo: view.leadingAnchor), scroll.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            stack.topAnchor.constraint(equalTo: scroll.contentLayoutGuide.topAnchor, constant: 22),
            stack.bottomAnchor.constraint(equalTo: scroll.contentLayoutGuide.bottomAnchor, constant: -22),
            stack.leadingAnchor.constraint(equalTo: scroll.contentLayoutGuide.leadingAnchor, constant: 20),
            stack.trailingAnchor.constraint(equalTo: scroll.contentLayoutGuide.trailingAnchor, constant: -20),
            stack.widthAnchor.constraint(equalTo: scroll.frameLayoutGuide.widthAnchor, constant: -40)])
        for (field, hint) in [(server, "服务器地址"), (login, "账号"), (password, "密码")] {
            field.borderStyle = .none
            field.attributedPlaceholder = NSAttributedString(string: MobileStrings.text(hint),
                attributes: [.foregroundColor: UIColor.label.withAlphaComponent(0.65)])
            field.backgroundColor = .secondarySystemBackground; field.layer.cornerRadius = 12; field.layer.borderWidth = 1
            field.font = .preferredFont(forTextStyle: .body); field.adjustsFontForContentSizeCategory = true
            field.leftView = UIView(frame: CGRect(x: 0, y: 0, width: 14, height: 1)); field.leftViewMode = .always
            field.rightView = UIView(frame: CGRect(x: 0, y: 0, width: 14, height: 1)); field.rightViewMode = .always
            field.autocorrectionType = .no; field.autocapitalizationType = .none
            field.heightAnchor.constraint(greaterThanOrEqualToConstant: 52).isActive = true
            field.addTarget(self, action: #selector(validateForm), for: .editingChanged)
        }
        server.keyboardType = .URL; login.textContentType = .username; password.textContentType = .password; password.isSecureTextEntry = true
        type.selectedSegmentIndex = profile?["serverType"] as? String == "custom" ? 1 : 0
        customOrigin = profile?["customOrigin"] as? String ?? ""; server.text = customOrigin
        serverRow.isHidden = type.selectedSegmentIndex == 0; login.text = profile?["login"] as? String
        updateFieldBorders()
        type.addTarget(self, action: #selector(modeChanged), for: .valueChanged); validateForm()
    }
    private func fieldRow(_ field: UITextField, title: String) -> UIStackView {
        let label = UILabel(); label.text = MobileStrings.text(title); label.font = .preferredFont(forTextStyle: .subheadline)
        label.adjustsFontForContentSizeCategory = true
        field.accessibilityLabel = label.text
        let row = UIStackView(arrangedSubviews: [label, field]); row.axis = .vertical; row.spacing = 8; return row
    }
    private func updateFieldBorders() {
        for field in [server, login, password] { field.layer.borderColor = UIColor.separator.resolvedColor(with: traitCollection).cgColor }
    }
    override func traitCollectionDidChange(_ previousTraitCollection: UITraitCollection?) {
        super.traitCollectionDidChange(previousTraitCollection); updateFieldBorders()
    }
    @objc private func modeChanged() {
        if type.selectedSegmentIndex == 0 { customOrigin = server.text ?? "" }
        else { server.text = customOrigin }
        serverRow?.isHidden = type.selectedSegmentIndex == 0; password.text = ""; validateForm()
    }
    @objc private func validateForm() {
        navigationItem.rightBarButtonItem?.isEnabled = login.hasText && password.hasText && (type.selectedSegmentIndex == 0 || server.hasText)
    }
    @objc private func cancel() { password.text = ""; dismiss(animated: true) }
    @objc private func send() {
        var input: [String: Any] = ["op": "login", "serverType": type.selectedSegmentIndex == 0 ? "official" : "custom",
            "login": (login.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines), "password": password.text ?? ""]
        if type.selectedSegmentIndex == 1 { input["origin"] = (server.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines) }
        if let id = profile?["id"] as? String {
            input["replaceProfile"] = id
            let confirmation = UIAlertController(title: MobileStrings.text("更新登录配置？"),
                message: MobileStrings.text("验证成功后替换此配置；更换服务器或账号需重新配对。"), preferredStyle: .alert)
            confirmation.addAction(UIAlertAction(title: MobileStrings.text("取消"), style: .cancel))
            confirmation.addAction(UIAlertAction(title: MobileStrings.text("继续"), style: .default) { [weak self] _ in self?.finish(input) })
            present(confirmation, animated: true)
        } else { finish(input) }
    }
    private func finish(_ input: [String: Any]) {
        password.text = ""; let callback = submit; dismiss(animated: true) { callback?(input) }
    }
}

private struct CloudFailure: LocalizedError {
    let message: String
    init(_ message: String) { self.message = message }
    var errorDescription: String? { message }
}

import Network
import WebKit

@_silgen_name("BridgeStart")
private func nodeStart(_ input: UnsafePointer<CChar>, _ secret: UnsafePointer<UInt8>) -> Int32
@_silgen_name("BridgeStop")
private func nodeStop()
@_silgen_name("BridgeStatus")
private func nodeStatus(_ login: Int32) -> UnsafeMutablePointer<CChar>?

final class Tailnet {
    static let shared = Tailnet()
    private var revision = 0
    private(set) var active: String?
    private(set) var authorizing = false
    private(set) var busy = false
    private var port: UInt16 = 1
    private var proxy: ProxyConfiguration {
        ProxyConfiguration(httpCONNECTProxy: .hostPort(host: "127.0.0.1", port: NWEndpoint.Port(rawValue: port)!))
    }
    static func configuration() -> URLSessionConfiguration {
        let config = URLSessionConfiguration.ephemeral
        config.proxyConfigurations = [shared.proxy]
        return config
    }
    private func secret() throws -> Data {
        var query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: (Bundle.main.bundleIdentifier ?? "Bridge") + ".tsnet",
            kSecAttrAccount as String: "node-key", kSecReturnData as String: true]
        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        if status == errSecSuccess, let data = item as? Data, data.count == 32 { return data }
        var bytes = [UInt8](repeating: 0, count: 32)
        guard status == errSecItemNotFound, SecRandomCopyBytes(kSecRandomDefault, 32, &bytes) == errSecSuccess else { throw GatewayURL.InvalidURL() }
        query.removeValue(forKey: kSecReturnData as String)
        query[kSecValueData as String] = Data(bytes)
        query[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        guard SecItemAdd(query as CFDictionary, nil) == errSecSuccess else { throw GatewayURL.InvalidURL() }
        return Data(bytes)
    }
    private func status(_ login: Int32 = 0) -> String {
        guard let raw = nodeStatus(login) else { return "failed" }
        defer { free(raw) }
        return String(cString: raw)
    }
    func close() {
        revision += 1
        busy = false
        active = nil
        authorizing = false
        port = 1
        WKWebsiteDataStore.default().proxyConfigurations = [proxy]
        nodeStop()
    }
    func open(_ base: String, done: @escaping (Bool) -> Void) {
        close()
        guard (try? GatewayURL.origin(base)) == base, let host = URL(string: base)?.host else { done(false); return }
        busy = true
        let ticket = revision
        let deadline = Date().addingTimeInterval(300)
        var started = false
        func poll() {
            guard ticket == revision else { return }
            do {
                guard Date() < deadline else { throw GatewayURL.InvalidURL() }
                let phase = status()
                if !started && phase != "closing" {
                    let root = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
                    let key = try secret()
                    started = (root.path + "|" + host + "|ios").withCString { spec in
                        key.withUnsafeBytes { nodeStart(spec, $0.bindMemory(to: UInt8.self).baseAddress!) == 1 }
                    }
                    guard started else { throw GatewayURL.InvalidURL() }
                } else if phase == "login" && !authorizing {
                    let link = status(1)
                    guard link.hasPrefix("https://login.tailscale.com/"), let url = URL(string: link) else { throw GatewayURL.InvalidURL() }
                    authorizing = true
                    UIApplication.shared.open(url)
                } else if phase.hasPrefix("ready:"), let selected = UInt16(phase.dropFirst(6)), selected >= 1024 {
                    if UIApplication.shared.applicationState == .active {
                        port = selected
                        WKWebsiteDataStore.default().proxyConfigurations = [proxy]
                        active = base
                        busy = false
                        authorizing = false
                        done(true)
                        return
                    }
                } else if !["login", "starting", "closing", "dialing"].contains(phase) { throw GatewayURL.InvalidURL() }
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.4, execute: poll)
            } catch { close(); done(false) }
        }
        poll()
    }
}
