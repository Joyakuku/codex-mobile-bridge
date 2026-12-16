# Code Assistant · HarmonyOS ARM64 私网版

首次点击「连接」，输入电脑 Serve 的 HTTPS 根地址，在浏览器授权设备。再次启动时，应用在显示聊天的同时连接最近验证的电脑。已有本机预览时可以继续阅读，联机后核对原会话。连接失败可重试、切换电脑或查看离线记录。见 [Linux 部署说明](../../docs/tailscale.md)。

ArkTS 管理前后台与授权，N-API 按需加载 Go tsnet。身份由 Asset Store 持有的密钥加密。在线请求经过仅允许目标主机 443 的 CONNECT 代理，保留证书校验。退后台时关闭回环监听和业务连接，暂停订阅、写入和下载。已就绪的 tsnet 节点可以随进程保留，系统可冻结或回收进程。浏览器授权等待最多五分钟，期间不开放后台代理。回前台仅在目标和网络快照匹配时重新探测节点和 HTTPS 端口，失败时重建。重新核验在线身份后恢复业务。取消、移除当前电脑、撤权或销毁页面会停止节点。受信任的手机系统及本机应用是安全前提，回环代理没有独立的调用方认证。

页面改动必须先读[前端维护规范](../../docs/frontend-maintenance.md)，仅适配现有 8.8 英寸 MatePad Mini，以竖屏为主。同机旋转、键盘和字号变化按容器轻量伸缩、换行和滚动。外观仅提供对话字号与主题，其他排版随应用版本统一更新。

## 工作台操作

- 从左侧向右滑打开会话栏，向左滑收起。按工作区查找、筛选或新建会话，底部进入设置。长名称单行省略。短按打开，长按管理所选会话，点击聊天顶栏标题查看详情。
- 从右侧向左滑打开工作区，向右滑收起。文件、Git、终端、侧聊及子智能体按当前能力显示。收起保留运行状态。结束临时侧聊或关闭运行中的终端需确认。
- 点「新建侧聊」每次都能选普通或临时。普通侧聊按主聊保存。在电脑 Codex 打开与平板相同的主聊，点标题栏「摘要」查看「侧聊」。也可在命令搜索中查找「切换摘要面板固定状态」。同项目下的其他主聊各有自己的列表。桌面列表未更新时可重新打开该主聊。电脑端仅存在于内存的临时分支不进入共享目录。平板列表在重新展开时核对，支持目录订阅的网关还会在列表可见时通知更新。
- 新网关支持同一主聊下多条临时侧聊，网关共可同时保有八条。结束只清除选中项，网关重启会清除全部临时侧聊。旧网关已有临时侧聊时，临时选项会明确提示打开已有记录。
- 主聊和侧聊各有一个输入框。加号打开工具。普通输入只在当前视图编辑，切换会话或覆盖安装前请保留需要的未发内容。旧版草稿、附件、终端和未知发送结果仍须单独核对，避免重复提交。
- 正文连续阅读。上滑回看或选择文字时暂停跟随，再次触底恢复。点按单行摘要查看活动。正常完成且已有最终结果后默认收起过程，点按可展开。询问和计划确认独立展示，提交以当前在线权限为准。
- 左侧会话栏打开时刷新并订阅目录和活动。旋转图标表示正在运行，琥珀标记表示等待用户回应。折叠项目分别汇总这两项。关闭侧栏或退后台后停止订阅。
- 文件树和主侧聊的 Markdown 附件默认排版，带行号的引用优先打开源码。主聊和项目文件可沿授权目录内的相对链接阅读文档、预览图片并逐级返回。侧聊只读取已经授权的文件。
- 跟随到末尾时，实时回复的普通文本按短语显示。回看、选字或开启减少动态效果时直接显示完整内容。实现边界见[实时阅读决策](../../.agents/notes/implemented/architecture/2026-12-16-harmony-live-reading.md)。

[ArkUI 开发入口](../../docs/architecture/harmony-arkts-visual-handoff.md)列出页面与服务。旧整页 ArkWeb 仅供参考，构建只准备局部渲染资源、图标与许可。

## 构建与验证

使用 Go 1.27.5 和 OHOS Native SDK。在仓库根目录执行以下命令。构建时使用临时 overlay，不修改 GOROOT。签名资料和产物不入库。

    (cd mobile/harmony/tsnet && go test -mod=readonly ./...)
    node --test tests/harmony*.test.cjs
    python3 -B -m unittest discover -s tests -p test_mobile_harmony_build.py
    python3 -B scripts/prepare-harmony.py --native-sdk /path/to/openharmony/native

使用 DevEco 构建 ARM64 HAP。保留原 N-API 模块名 libbridge_cloud.so 以兼容现有项目配置，该模块只导出 privateNet。无需 Rust 云库。

## 真机覆盖安装与核验

使用与已安装应用匹配的包名和签名。只选中目标设备。覆盖前确认设备空闲、输入已保留，并核对没有正在进行的上传或写入。以下命令在构建工程根目录执行，使用已签名的调试包。

    hdc list targets
    hdc shell bm dump -n io.github.try2love.codexbridge.harmony.experimental
    hdc install -r entry/build/default/outputs/default/entry-default-signed.hap
    hdc shell bm dump -n io.github.try2love.codexbridge.harmony.experimental

对照两次查询中的 `installTime` 和 `updateTime`。首次安装时间应保持不变，更新时间应推进。获得启动验证授权后再执行以下命令。

    hdc shell aa start -a EntryAbility -b io.github.try2love.codexbridge.harmony.experimental

若签名不匹配，先核对签名配置，避免卸载导致设备身份丢失。启动后观察是否自动恢复原电脑，检查是否可复用授权、加载工作台并收到新消息。在设置的「关于」里查看「本次运行耗时」。同一网络短切后检查「检查保留节点」「节点已复用」「恢复核验通过」及编辑状态。切换移动数据、进程被回收或探测失败后检查「节点启动」。分别记录直连、中继和路径未知，核对旧连接已失效、同一视图内的输入仍在、没有自动重发。浏览器授权期间只限时保留节点。进程被回收后不保证未发输入恢复。

同机覆盖、阅读、长按和恢复的实测范围见[真机记录](../../docs/architecture/harmony-visual-progress.md)、[能力与缺口](../../docs/architecture/harmony-native-coverage.md)和[私网测量](../../docs/architecture/private-link.md#本轮验证范围)。
