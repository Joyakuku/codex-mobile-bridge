# 桌面版本发布与更新

## 适用范围

本页供维护桌面更新器及其兼容测试使用。个人版在 Linux 上按[私网更新与重启步骤](tailscale.md#更新工作台与重启网关)维护网关。Linux 桌面包采用手动更新，先核验任务并保留数据目录。鸿蒙使用[同签名覆盖安装](../mobile/harmony/INSTALL.md)。

## 桌面更新器

支持应用内更新的桌面构建从固定的 GitHub Release 源检查版本。用户确认更新后才发起安装，按发布通道决定可选版本。

可选择“跳过此版本”以停止该版本的自动提醒；按发布通道分别记忆，后续新版本不受影响。手动检查仍可查看并安装被跳过的版本。

下载阶段网关保持在线。Linux 桌面包可检查更新并下载经签名清单核验的文件。DEB 交给系统安装器，AppImage 在文件管理器中定位。用户完成安装后再核对运行版本。旧版清单缺少对应 Linux 包时，只提供手动下载入口。

macOS 和 Windows 支持自动替换的 ZIP 在签名、哈希、解压路径和包版本检查通过后，才进入下文的安装事务。数据目录独立于应用目录，更新时保留既有配置和历史数据。旧手机绑定不授予私网访问权限。

安装目录需要当前用户可写，数据目录不能放在应用安装目录内部。
macOS 更新签名与 Apple Developer ID、公证是不同机制；该功能不会让应用获得 Apple 公证或 Windows 证书签名。

## 发布流程

向 `main` 合并或推送源码会运行测试 CI，不自动打包或发布。以下流程适用于获准发布完整版本时。单独更新个人设备按[覆盖安装说明](../mobile/harmony/INSTALL.md)执行。

1. 同步 `package.json`、`package-lock.json`、Android、iOS 和鸿蒙的发行版本，核对各平台构建号，更新 `RELEASE_NOTES.md`。保留原有应用身份和签名。鸿蒙的 [构建脚本](../scripts/build-mobile-harmony.py)会核对 `versionName` 与 `package.json` 一致。
2. 仓库 Actions Secret `UPDATE_SIGNING_KEY` 必须对应 `desktop/features/updates/update-public-key.pem` 中的 Ed25519 公钥。私钥不提交、不放入构建产物；不要重新生成公钥覆盖现有更新身份。
3. 运行源码测试并核对五个桌面目标的安装、架构、签名、启动、更新交接、失败恢复与配置保留。Linux 网关升级和回滚后通过 Serve 复核身份与来源。其余平台按兼容性范围验证桌面包。
4. 推送匹配版本的 tag，或对已有版本标签手动运行[发布草稿工作流](../.github/workflows/release.yml)。它验证版本与签名身份，收集桌面和 iOS 产物，签署桌面更新清单并创建草稿。
5. 从同一提交用原签名生成 Android APK，并给[鸿蒙未签名构建](../.github/workflows/harmony.yml)传入该提交的 `source_ref`。鸿蒙产物包括未签名 HAP 和源码 ZIP。该工作流独立于发布草稿，成功构建不代表已经签名、安装或通过真机验收。
6. 按[发布清单](../scripts/release-assets.cjs)收齐 16 个文件，运行 `node scripts/release-assets.cjs verify <目录> --write-checksums` 生成覆盖全部文件的 `SHA256SUMS.txt`。补传 Android、鸿蒙产物并替换草稿中的校验文件。重新下载全部资产，运行 `node scripts/release-assets.cjs verify <目录>`。完整性、签名和资产核验通过后方可在授权范围内发布，失败时保留草稿排查。

| 交付内容 | 文件数 | 校验范围 |
| --- | ---: | --- |
| macOS arm64、x64 的 DMG 和 ZIP，Windows x64 的 Setup 和 ZIP | 6 | 全部计算校验和，其中 3 个 ZIP 另由更新清单签名认证 |
| Linux x64、ARM64 的 DEB 和 AppImage | 4 | 全部计算校验和并由更新清单签名认证 |
| Android APK、iOS 未签名 IPA 和源码 ZIP、鸿蒙未签名 HAP 和源码 ZIP | 5 | 全部计算校验和，设备安装另核对应用身份与签名 |
| `bridge-update.json` | 1 | 校验和及 Ed25519 签名验证 |

[签名脚本](../scripts/sign-update.cjs)把清单的原始 JSON 字节编码为 Base64，写入 `bridge-update.json` 的 `payload`，并将对应的 Ed25519 签名写入 `signature`。载荷包含 schema、版本、数据格式、说明、平台文件名、大小和 SHA-256。App 先用内置公钥验签，再核对目标平台、版本和文件。常规更新只接受更高版本，显式切换历史版本另行确认兼容性和数据备份。

## macOS 与 Windows 的 ZIP 安装事务与恢复

私有 stdio 的 `update-prepare` 在应用所在目录建立 `.cmb-update-*`，校验并展开包、验证 macOS 签名和内置运行时，然后复制旧运行时作为独立更新进程。手机 HTTP 接口不提供更新操作。

`update-apply` 等原 App 退出后替换目录，等待新版 App 确认加载，并在需要时恢复网关。失败时尝试还原 `previous` 并启动原版本。Windows ZIP 覆盖更新保留已有卸载程序与快捷方式，并更新对应的当前用户卸载版本信息。

更新进程的工作目录必须是安装目录的父目录。Windows 会锁定进程的工作目录，即使更新程序本身已复制到临时目录，也无法移动仍被它用作工作目录的旧安装目录。不要将工作目录设为事务目录，避免重启后的 App 继承它，影响下次更新时的清理。

1.1.0 已修复更新器工作目录。此前发布的 beta.7 和 1.0.0 没有设置这一工作目录。从安装目录启动后，应用内更新可能出现 `WinError 32` 并恢复原版本。遇到这种情况，在托盘选择「停止网关并退出」，然后运行目标版本的 Windows `Setup.exe`，安装到原位置；不需要先卸载或删除网关数据。已安装的旧版本负责启动更新器，因此仅发布新版下载包无法修复旧版本本次更新的启动行为。

更新结果位于数据目录的 `desktop-update-result.json`，更新进程日志为 `desktop-update.log`。成功后保留一份旧应用，在下次更新准备时清理。失败的事务目录保留供恢复；异常断电、磁盘损坏或权限变化仍可能需要手动恢复 `previous`。这些情况下不要删除备份。

自动清理仅处理 `plan.json` 中目标安装路径匹配的事务，且只删除明确成功或已恢复的事务。辅助进程已启动但没有最终结果，或目录中仍有未确认恢复的 `previous` / `failed` 时，阻止后续更新并保留整个事务；超时或进程退出不能证明恢复完成。未知归属及其他安装副本的事务不作修改。
