# Codex Mobile Bridge · Personal private network

[Private network edition 0.3 release notes](RELEASE_NOTES.md#private-03) · [Download the 0.3 source](https://github.com/Joyakuku/codex-mobile-bridge/archive/refs/tags/0.3.zip)

[中文](README.md) · [Documentation](docs/README.md) · [Private network setup](docs/tailscale.md) · [Architecture](docs/architecture/README.md)

Run the gateway on Linux behind the system Tailscale Serve service. Mobile clients join the private network through embedded tsnet. Use the computer’s Serve HTTPS root address and authorize the device when prompted. The gateway verifies the Serve peer and binds each session to the device. There is no separate gateway password or pairing step.

**Restrict access to port 443 in your tailnet policy.** Devices that can reach the workbench can operate connected clients, files and terminals. Keep Funnel disabled. SSH remains available for existing development sessions.

## Code Assistant on HarmonyOS

Connect to the computer’s Serve HTTPS address on the first launch. Returning users can read a verified local preview while the app reconnects. When the same chat is available online, the reader keeps its position. Notifications and an explicit blank start take priority.

Swipe right from the left side to open workspaces. Long chat names fit on one line. Tap a chat to open it, press and hold to manage it, or tap the title above the conversation for details. Swipe left from the right side for files, Git, terminals, side chats and agents. Reverse each gesture to close the panel.

Main and side chats have separate input, queues and approvals. Save any unsent text you need before changing chats. The online editor does not persist or sync ordinary drafts. Tap a progress summary to inspect steps. Completed turns normally show the question and final answer. Hiding a panel keeps tasks and terminals running. Ending a temporary chat or closing a running terminal requires confirmation. Restarting the gateway clears temporary chats and ends gateway-managed terminals.

## Other clients and maintenance

Android, iOS, desktop and browser clients keep their existing navigation. Account and release controls depend on the client. Preserve application identity and signing keys when upgrading.

- [HarmonyOS guide](mobile/harmony/README.md) and [mobile clients](mobile/README.md)
- [CLI sessions](docs/codex-cli.md), [message management](docs/message-management.md) and [file previews](README.md#文件阅读与预览)
- [Contributing](CONTRIBUTING.md), [test entry points](tests/README.md) and [frontend maintenance](docs/frontend-maintenance.md)
- [License](LICENSE) and [notices](NOTICE)
