# Linux desktop support

The private gateway runs on Linux with [Tailscale Serve and systemd](tailscale.md#linux-开机自启). The desktop controller is optional. Desktop IPC requires the corresponding client to be running. The package and IPC notes below cover different checks.

## Scope

| Target | Build baseline | Packages | Current validation |
| --- | --- | --- | --- |
| Linux x64 / amd64 | Ubuntu 22.04 x64 | amd64.deb, x86_64.AppImage | Native CI installation and isolated GUI checks |
| Linux ARM64 / aarch64 | Ubuntu 22.04 ARM64 | .deb, AppImage | Native CI installation and isolated GUI checks; hardware IPC testing pending |

ARM means ARM64 here, not 32-bit ARM. Windows ARM64 is outside this change.
Other Linux distributions may run the AppImage, but are not yet validated.
The desktop App itself must work on the target OS and expose compatible IPC;
packaging the bridge does not establish compatibility with every App version.

User-supplied diagnostics from an Ubuntu 22.04 x64 VM confirmed this layout:

```text
Installed package: chatgpt 26.930.31730
/usr/bin/chatgpt -> /usr/lib/chatgpt/codex-launcher
Bundled runtime: /usr/lib/chatgpt/resources/codex
codex:// handler: chatgpt.desktop
```

Runtime discovery resolves desktop launchers, checks their bundled resources,
then common installation directories and finally a PATH CLI. Nonstandard
installations can set the runtime path explicitly in Advanced settings or with
`--codex-bin`. Discovery does not launch the desktop or send model requests.
Linux uses `xdg-open` for desktop links and `ip -j -4 address show up` for IPv4
enumeration; the existing hostname fallback remains available if `ip` fails.

For local Linux Codex chats, the permission picker checks the installed runtime's
profiles, workspace policy and desktop preferences when opened and again before
applying a change. Unavailable modes stay disabled with an explanation. A runtime
supporting guardian approval does not by itself confirm that the desktop has
enabled that option. Side-chat permission changes wait for a settings notification
from the matching child thread; an empty RPC acknowledgement is not treated as a
successful change. These compatibility checks do not change SSH or macOS/Windows
permission handling.

Current discovery resolves symlinked shell launchers to an executable sibling
GUI, including the Ubuntu `codex-launcher` / `ChatGPT` layout. It never executes
launch scripts during discovery, and ignores non-executable files and standalone
`codex` / `claude` CLI binaries. Claude's native Console auto-connection helper
currently supports macOS and Windows only; Linux reports that limitation.

## CLI access

Use Codex CLI and Claude Code locally or through configured SSH hosts. Read saved history, resume closed sessions, create chats in known projects and send replies. Codex supports model/effort, Skills, permissions and Goal controls on compatible native runtimes. Claude Code supports models, permissions, Skills, file uploads, approvals and interrupt.

Each CLI has its own account section for API profiles, model listing and connectivity checks. Optional local synchronization reports its result separately from Desktop; remote hosts retain their own configuration. Live or unverifiable Claude writers are protected from takeover.

Claude Desktop Console auto-connection remains available on macOS and Windows only; Claude Code CLI is a separate Linux integration. See the [CLI guide](codex-cli.md) for usage and [verification](../VERIFICATION.md) for development records.

## Build on the Target Architecture

Use Ubuntu 22.04 or a compatible build environment, Node.js 24, Python 3.9+
(CI uses 3.13), npm, and the project's pinned desktop requirements. Build the
Python runtime and Electron app on the same OS and architecture. An ARM64
Electron shell cannot run an x64 Python runtime.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-desktop.txt
npm ci
python scripts/build-desktop.py
```

On an x64 host:

```sh
npm run build:linux -- --x64
```

On an ARM64 host:

```sh
npm run build:linux -- --arm64
```

The build hook rejects missing or mismatched gateway metadata. Outputs go to
`dist/desktop/Codex-Mobile-Bridge-<version>-Linux-<arch>.deb` and `.AppImage`.
For x64, electron-builder uses `amd64` in .deb filenames and `x86_64` in
AppImage filenames. Both ARM64 package formats use `arm64`.
The [release verifier](../scripts/release-assets.cjs) checks all four Linux
packages against both `SHA256SUMS.txt` and the signed desktop update manifest.

To test the local build without installing it over an existing package:

```sh
./start-linux.sh
```

This opens the compiled desktop with separate preferences in `.local/linux-preview`. The controller log is `desktop.log` in that directory. Set `CMB_DATA_DIR` to use another directory. A separate controller profile can still refer to the original Codex data. Check active processes and tasks before starting a gateway. The local TCP port provides health checks only.

The terminal tests use zsh when installed and otherwise exercise Bash with an
isolated startup file. A minimal Ubuntu desktop does not need zsh for testing.

## Install and Launch

After obtaining a verified package for your architecture, compare its SHA-256
with the release checksums. Run the bridge as the same ordinary desktop user
that runs ChatGPT/Codex, never with `sudo`.

For a .deb, replace the example filename with the actual downloaded package:

```sh
sudo apt install ./Codex-Mobile-Bridge-VERSION-Linux-amd64.deb
codex-mobile-bridge
```

The .deb declares its desktop libraries, `xdg-utils`, and `iproute2`. For
AppImage, grant execute permission to that file and run it as your user. If
the environment cannot mount AppImages, try its `--appimage-extract-and-run`
option or prefer the .deb. Do not disable Chromium's sandbox or run the GUI
as root to work around startup failures.

Keep the original desktop App running. The bridge retains the shared Chinese
and English interface and stores preferences under Electron's user data
directory, not under `/opt`. Closing the Linux control window leaves the
gateway running. Reopen the App to manage it; click Stop before closing if you
want the gateway stopped. Linux does not depend on a GNOME tray extension.

Packaged Linux builds can check for updates and download verified packages.
The controller opens the system installer for a .deb or shows the downloaded
AppImage in the file manager. Check active tasks and stop the affected gateway
before replacing the running installation. Exit the controller, keep the user
data directory and verify the version after installation. See the
[update and recovery guide](desktop-updates.md) for the platform differences.

## Source Mode and Desktop IPC

Follow the [private gateway instructions](tailscale.md) to start one instance. The local TCP port serves health checks only. Serve forwards private HTTPS traffic to the gateway’s Unix socket. This also applies inside a Linux VM.

Run this in the logged-in desktop session. A headless SSH session may lack the
display/session bus needed by `xdg-open`. The default Unix socket is
`${CODEX_HOME:-$HOME/.codex}/ipc/ipc.sock`; set `--ipc-path` or the Advanced
setting if the installed App uses another endpoint. Verify the socket instead
of assuming its location:

```sh
ls -l "${CODEX_HOME:-$HOME/.codex}/ipc/"
xdg-mime query default x-scheme-handler/codex
/usr/lib/chatgpt/resources/codex --version
```

Keep the desktop IPC socket local. Inspect the gateway service, Serve target and tailnet access policy separately.

## Validation

See the [test guide](../tests/README.md) for source and platform checks. Verify package metadata and GUI startup separately from IPC, read-only listing, and an explicitly authorized conversation. A headless test does not cover Wayland, native dialogs or a physical device reconnecting through Serve.
