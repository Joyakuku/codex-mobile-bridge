# 个人私网版文档

日常使用从 [Linux 网关与 Serve](tailscale.md) 和 [鸿蒙 Code Assistant](../mobile/harmony/README.md) 开始。当前部署只支持 Linux 网关。其余操作系统的适配、兼容数据与隔离验证不提供其他网络入口。

## 鸿蒙

| 要解决的问题 | 唯一维护位置 |
| --- | --- |
| 怎样连接、浏览、管理会话、覆盖升级 | [使用说明](../mobile/harmony/README.md) · [覆盖安装](../mobile/harmony/INSTALL.md) |
| 页面应如何显示、操作和恢复 | [前端维护规范](frontend-maintenance.md) |
| 修改哪个 ArkUI 页面、数据服务或打包入口 | [原生开发入口](architecture/harmony-arkts-visual-handoff.md) |
| 哪些行为已经验证、哪些仍缺证据 | [A01–A16 验收矩阵](architecture/harmony-native-coverage.md) · [同机对照](architecture/harmony-visual-progress.md) |
| 连接慢、切网、回前台或恢复阅读 | [连接排查](tailscale.md#连接恢复与排查) · [链路与分段实测](architecture/private-link.md) |

## 网关与共享业务

- [Linux 开机自启](tailscale.md#linux-开机自启) · [重启前检查](tailscale.md#更新工作台与重启网关) · [可选的重启排队](tailscale.md#可选的重启排队)
- [历史与实时控制](architecture/history-control-separation.md) · [Codex CLI](codex-cli.md) · [Claude 与 DeepSeek Harness](deepseek-harness.md) · [Antigravity](antigravity.md)
- [新建项目聊天](project-chats.md) · [消息队列与未确认记录](message-management.md) · [审查与引用](output-interactions.md) · [文件与上下文用量](architecture/file-actions-and-client-usage.md)

## 桌面、浏览器与 Android / iOS

这些界面使用各自的操作入口。账号、额度、更新和 Web 显示设置按实际能力提供，鸿蒙设置以原生规范为准。

- [移动端](../mobile/README.md) · [文件与预览](../README.md#文件阅读与预览) · [Webhook 通知](webhook-notifications.md)
- [账号与接入](account-switching.md) · [账户信息与桌面更新](account-insights.md) · [额度显示](quota-display.md) · [恢复后自动继续](quota-continuation.md)
- [Linux 桌面](linux.md) · [桌面更新机制](desktop-updates.md) · [Windows 隔离验证](windows-preview3-local.md) · [WSL 适配](wsl-codex.md) · [WSL 账号](wsl-accounts.md) · [macOS 旧凭据](macos-credentials.md)

## 开发与验证

[项目规则](../AGENTS.md) · [项目 Skill](../.agents/skills/README.md) · [架构导航](architecture/README.md) · [协议与安全](../ARCHITECTURE.md) · [Web 模块](../web/README.md) · [贡献流程](../CONTRIBUTING.md) · [测试入口](../tests/README.md)
