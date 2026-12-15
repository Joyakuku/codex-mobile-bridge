# 项目开发导航

本分支是个人私网版。Linux 后台网关复用系统 Tailscale Serve，手机端统一内嵌 tsnet。禁止恢复局域网、独立云服务、SSH 转发或公开入口。保留业务会话使用的 SSH。参见[私网接入决策](.agents/notes/implemented/architecture/2026-12-13-private-only.md)。

先读 [docs/architecture/README.md](docs/architecture/README.md)，按功能、客户端和操作系统定位改动。运行与协议约束见 [ARCHITECTURE.md](ARCHITECTURE.md)。

## 规则与分工

用户最新确认的设计决定目标。产品行为以当前源码和测试核对，验收结论以对应版本的记录为限。设计与实现有差异时，列入待验或缺口。旧提案、历史笔记、版本记录和第三方 Skill 示例不能覆盖现行项目要求。更新规则时修改归属文档，同步入口和链接，删除已被替代的操作指南。

开发与验收流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。新增依赖须通过模块边界检查；不要通过扩大例外清单掩盖无关跨层调用。

- 修改鸿蒙页面或影响鸿蒙的共享前端前，先读[前端维护规范](docs/frontend-maintenance.md)，再查[ArkTS / ArkUI 开发入口](docs/architecture/harmony-arkts-visual-handoff.md)。鸿蒙工作台只维护 `mobile/harmony/`。旧整页 ArkWeb 在 `mobile/reference/harmony/`，仅供对照，不参与构建。
- Web 的宿主适配归 `web/hosts/`，宽窄布局归 `web/layouts/`，两端共同注入脚本归 `mobile/shared/web/`。遵循各自 `AGENTS.md`；原生运行环境与窗口尺寸必须独立。
- `bridge/features/` 放共享业务；`bridge/clients/` 放 Codex、Claude、DeepSeek 协议；`bridge/platforms/` 放原生系统操作。遵循目标平台子目录的 `AGENTS.md`。
- 平台实现不能反向导入客户端或业务模块。共用规则不复制到各系统；操作系统指本机还是 SSH 目标，必须分清。
- 保留原桌面会话的 owner/provider/auth/cwd；被动读取和通知不得启动或切换会话。发送/授权/停止不得加入只读请求合并。写入结果未知不得自动重放。
- 停止应用、切换账号、恢复接入前即时核验进程身份和任务；展示缓存不能作为安全判断。私网来源、CSRF、文件边界、重定向限制不能为了某系统适配而放宽。
- 旧 Python 模块路径不再是入口；用明确的新 import，不要加全局模块别名。对照表：`docs/architecture/path-map.json`。
- 迁移网页资源时保持公开 URL 与脚本顺序，同步 `web/assets.json`、固定资源白名单和桌面资源清单。SSH 注入的源模块必须保持远端独立可执行，同步 `scripts/gateway-resources.json`。
- 验证入口见 [tests/README.md](tests/README.md)。`python -B scripts/test-backend.py --source-only` 不执行 Swift 或 Windows 原生编译/执行夹具；`npm run test:desktop` 自动发现真正的 Node 测试。浏览器夹具单独运行，不可将加载或空跑算作通过。
- 真实客户端操作、构建、安装、推送、版本号及发布按本次用户授权范围执行。源码整理不隐含这些授权。
- `.tmp/` 放临时测试文件；`.local/` 放本机运行数据与本地归档；二者均不提交。不要提交凭据、聊天数据、安装包或测试截图。

## 鸿蒙私网与 Linux 网关

- 鸿蒙 ARM64 私网入口由 `mobile/harmony/entry/src/main/ets/services/PrivateNetwork.ets` 管理授权、路由和前后台，`mobile/harmony/tsnet/` 负责节点与隧道。只允许选定的 Serve 主机和 HTTPS 443，保留证书校验、设备来源和 CSRF 校验。私网失败不得切到公网或自动开启 Funnel。
- 鸿蒙退后台时暂停业务并关闭回环代理和已有连接，已就绪的 tsnet 节点随系统调度保留，不申请后台保活。仅限同一电脑、同一路由重新探测后复用，恢复写入前重新核验身份。移除当前电脑、撤销授权、取消连接或销毁页面时关闭节点。浏览器授权期间限时保留。修改后按[鸿蒙说明](mobile/harmony/README.md)验证身份恢复、取消、前后台重连和移动数据。分别记录直连与 DERP 证据。
- [Linux 开机自启](docs/tailscale.md#linux-开机自启)可由用户级 systemd 管理网关，Serve 由 tailscaled 持久化。操作前核对端口所有者、运行任务和转发目标，避免与桌面端或临时网关重复启动。私网域名、授权链接和本机配置不入库。

## 项目级 Agent Skills

按[项目 Skill 清单](.agents/skills/README.md)读取适用的仓库版本。非平凡改动使用 `write-notes-like-deepseek`。鸿蒙、Apple 平台和跨平台界面设计与评审使用 `apple-design`，按目标平台取用。
