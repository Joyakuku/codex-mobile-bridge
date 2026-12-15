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

test('iOS home has one private connection entry with a scalable touch target', () => {
  const connections = method('private func homeConnections()', 'private func computerHeading(');
  assert.match(connections, /button\("Tailscale 私网", symbol: "network", primary: true\).*self\?\.manualAddress\(\)/);
  assert.match(connections, /address\.heightAnchor\.constraint\(greaterThanOrEqualToConstant: 48\)\.isActive = true/);
  assert.match(connections, /return card\(\[address\]\)/);
  assert.doesNotMatch(connections, /icloud|qrcode|scan\(|cloudDirectory\(/);
});

test('settings, saved connections and notifications only open the private route', () => {
  assert.doesNotMatch(app, /func (cloudDirectory|pairCloud|openCloud|addCloud)\(|CloudLoginForm/);
  const settings = method('@objc private func settings()', 'private func checkUpdate(');
  assert.doesNotMatch(settings, /"云服务"|"管理云服务"|symbol: "icloud"/);
  const connect = method('private func connect(', '@objc private func refresh()');
  assert.match(connect, /guard cloud == nil, .*GatewayURL\.origin\(address\).*GatewayURL\.same\(url, address\)/);
  assert.match(method('func openSaved(', 'private func binding('), /guard !CloudConnection\.isArchiveOrigin\(address\), saved\.contains\(address\)/);
});
