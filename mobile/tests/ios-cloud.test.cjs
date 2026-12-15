'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const app = read('mobile/ios/BridgePreview/App.swift');
function method(start, end) { return app.slice(app.indexOf(start), app.indexOf(end, app.indexOf(start))); }

test('iOS links the embedded private network library and packages its source and license', () => {
  const project = read('mobile/ios/BridgePreview.xcodeproj/project.pbxproj');
  const account = read('mobile/ios/BridgePreview/CloudAccount.swift');
  assert.match(project, /CloudAccount\.swift in Sources/);
  assert.match(project, /path = \.\.\/harmony\/tsnet\/LICENSE\.tailscale/);
  assert.match(project, /BRIDGE_TSNET_LIBRARY = "\$\(DERIVED_FILE_DIR\)\/libbridge_tsnet\.a"/);
  assert.match(project, /OTHER_LDFLAGS = \([^\n]+"\$\(BRIDGE_TSNET_LIBRARY\)"/);
  assert.match(project, /build-mobile-tsnet\.py/);
  assert.doesNotMatch(project, /CMB_CLOUD_LIBRARY_PATH|build-mobile-cloud-prototype/);
  for(const name of ['BridgeStart','BridgeStop','BridgeStatus'])assert.ok(account.includes('@_silgen_name("'+name+'")'));
  assert.match(account,/done\(\.failure\(CloudFailure\("仅支持 Tailscale 私网"\)/);
  const builder = read('scripts/build-mobile-ios.py');
  for (const source of ['mobile/harmony/tsnet/go.mod','scripts/build-mobile-tsnet.py','mobile/ios/BridgePreview/CloudAccount.swift'])assert.ok(builder.includes(source)&&fs.existsSync(path.join(root,source)),source);
  assert.match(builder, /'LICENSE', 'NOTICE', 'LICENSE\.tailscale'/);
});

test('iOS settings opens the independent cloud page and pairing is an explicit device action', () => {
  const settings = method('@objc private func settings()', 'private func checkUpdate(');
  assert.match(settings, /MobileStrings\.text\("云服务"\)[^\n]+/);
  assert.match(settings, /self\?\.cloudDirectory\(\)/);
  const directory = method('private func cloudDirectory()', 'private func addCloud(');
  assert.match(directory, /MobileStrings\.text\("国内直连最佳"\)/);
  assert.match(app, /"国内直连最佳": "Best for direct access in China"/);
  const refresh = method('private func refreshCloud()', 'private func renderCloud(');
  assert.doesNotMatch(refresh, /requestPairing|"op": "pair"/);
  const pairing = method('private func pairCloud(', 'private func openCloud(');
  assert.match(pairing, /"op": "requestPairing"/);
  assert.match(pairing, /"op": "pair"/);
  assert.match(pairing, /scan\(result: pair\)/);
  assert.match(pairing, /"binding": binding, "code": code/);
});

test('iOS home has one private connection entry with a scalable touch target', () => {
  const connections = method('private func homeConnections()', 'private func computerManagement(');
  assert.match(connections, /button\("Tailscale 私网", symbol: "network", primary: true\).*self\?\.manualAddress\(\)/);
  assert.match(connections, /address\.heightAnchor\.constraint\(greaterThanOrEqualToConstant: 48\)\.isActive = true/);
  assert.match(connections, /return card\(\[address\]\)/);
  assert.doesNotMatch(connections, /icloud|qrcode|scan\(|cloudDirectory\(/);
});

test('a verified cloud loopback view keeps direct gateway settings and uses a private WebView', () => {
  const connect = method('private func connect(', '@objc private func refresh()');
  assert.match(connect, /if cloud == nil \{ var all = saved;[^\n]+defaults\.set\(address, forKey: "active"\)/);
  assert.match(connect, /cloudView \? \.nonPersistent\(\) : \.default\(\)/);
  const open = method('private func openCloud(', 'private var web: WKWebView?');
  assert.match(open, /CloudConnection\(value: value/);
  assert.match(open, /self\.connect\(target, address: connection\.archiveOrigin, cloud: connection\)/);
  assert.doesNotMatch(open, /UIApplication\.shared\.open|SFSafariViewController/);
});
