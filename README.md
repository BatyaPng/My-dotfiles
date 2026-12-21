# dotfiles

Configs for [GNU Stow](https://www.gnu.org/software/stow/). The repo mirrors
`$HOME`, so `stow .` links the files selected by the branch.

| Branch    | Device                                     |
|-----------|--------------------------------------------|
| `main`    | Device-independent configs                 |
| `pc`      | Home PC (NVIDIA RTX 2080 Ti, Fedora KDE)   |
| `laptop`  | ThinkPad E16 Gen 2 (Fedora KDE)            |
| `work-pc` | Work machine (Linux Mint, KDE Wayland)     |

Device branches are `main` plus a few commits with that device's
differences. Shared changes go to `main`, then each device branch is
rebased on it:

```sh
git switch pc && git rebase main
```

## Install

GNU Stow owns the files. Run `stow .` from `~/.dotfiles` to link the checked
out branch. Shared links include Bash, tmux, Neovim, VS Code and Obsidian.
On main, Stow excludes Plasma settings, Spectacle and desktop-specific units.
The laptop, pc and work-pc branches enable their own Plasma settings. Keep machine-specific files on the corresponding device branch.

Setup reads the OS from /etc/os-release. Linux Mint uses apt-get. The
work-pc branch includes Plasma Wayland and distro Spectacle. It leaves
the clipboard bridge and Bluetooth service disabled unless already enabled.
Both Plasma profiles support a local resident Spectacle build. Mint skips DNF, RPM, Docker
setup and automatic input group changes. On Mint,
use `./setup --dry-run` to inspect the plan. The installer needs Python 3.10+
and Git. Older Mint releases can still run `stow .` with a compatible Stow.

For a new Fedora KDE account, use one command.
Replace `laptop` with `main` for the shared setup.

```sh
git clone -b laptop git@github.com:BatyaPng/My-dotfiles.git ~/.dotfiles && ~/.dotfiles/setup --full
```

For an existing checkout run `~/.dotfiles/setup`. It compares the current
checkout with the installed system, prints differences and asks once before
making changes. Press Enter to cancel. Answer `y` or `yes` to apply the listed
repairs and check again. A clean system needs no confirmation.

The check covers tracked Stow links, distribution packages, Flatpaks, VS Code
extensions and the main worktree. Fedora also checks Neovim plugin revisions,
and Fedora Plasma checks the desktop services. Plasma profiles check the
resident Spectacle build when the installed version is supported.
Plasma profiles offer the patched Waypipe build even if the distribution
package is present. The shared profile checks an existing patched installation.
Kanata, Docker and local RPMs remain opt-in. Explicit install flags run the
installer directly. Use `--dry-run` with those flags to preview it.

Run as the desktop
user in a Plasma session. The installer requests sudo for system changes.
Use `--dry-run --full` to inspect the plan first. Files that conflict with
tracked links are moved into private directories under
`~/.local/state/dotfiles/backup-*` before Stow runs. Check the full-access
Codex setting below. Sign out and back in for input groups and Plasma.

| Command | Scope |
|---|---|
| `stow .` | Link files only, with normal Stow conflict handling |
| `./setup --links-only` | Back up conflicts, run Stow and initialize missing Plasma files |
| `./setup --save-kde` | Save the Plasma layout and global shortcuts to device templates |
| `./setup` | Check the current profile and offer to repair differences |
| `./setup --check` | Report only. Exit 0 when clean, 1 on differences or errors |
| `./setup --full` | On Fedora, also install Kanata with input device access and rootless Docker |
| `./setup --kanata` or `./setup --docker` | Add just one optional component |
| `./setup --stock-spectacle` | Skip building Spectacle |

Use `--rpm /path/to/trusted.rpm` for each additional NoMachine or Throne
package. Agent images require installed native Claude and Codex binaries.
The proxy unit is enabled only when Xray and its private config exist.
Keep logins, proxy credentials and Obsidian secrets outside Git.
On device branches setup creates the main worktree for `git tomain`
when origin/main is available. Update older device branches from main
before using setup.

`.stowrc` sets `--no-folding`: every file is linked on its own, so programs
that create files next to their config (e.g. `systemctl --user enable`)
don't write into the repo.

### Plasma layout and global shortcuts

On `laptop`, `pc` and `work-pc`, run `./setup --links-only` before the
first Plasma login to initialize missing files from the device templates.
Normal setup also offers this step. Stow skips the live files and their
templates. The shared branch has no templates.

Setup preserves existing local files. If upgrading an older checkout,
back up both files before changing branches or updating Git.

```sh
backup=$(mktemp -d "$HOME/plasma-backup.XXXXXXXX")
cp -L ~/.config/{plasma-org.kde.plasma.desktop-appletsrc,kglobalshortcutsrc} "$backup/"
```

Setup converts old Stow links into regular files using their current
contents or, for broken links, the device templates. During shortcut
migration it redirects the old, ignored path to the local file because
a running KWin can keep writing there until logout. Restore a preferred
backup to the local files while signed out of Plasma.

Run `./setup --save-kde` to save both local files to the device templates.
Review the changes for private data before committing.

```sh
git diff -- .config/{plasma-org.kde.plasma.desktop-appletsrc,kglobalshortcutsrc}.template
```

Setup omits desktop file positions and unassigned activity and widget
shortcuts. It substitutes the home directory in the layout and adapts
single-activity layouts to the target profile. Wallpaper files, plugins
and external wallpaper services must be present on the destination.
Saving does not stage, commit or publish anything.

In a running Plasma session, `./setup` also offers to sync the application
launcher and Spectacle launch, full desktop and region shortcuts over
D-Bus. It reads `.config/kglobalshortcutsrc.template`, including uncommitted
changes. Save intentional local changes before syncing. Setup releases
an overlapping Previous Activity key only when the profile disables that
action. It reports conflicts with other actions. `./setup --check` only
inspects the session. `--links-only` skips live sync.

## Codex permissions and status line

**Full access is enabled by default.** Stowing this config lets Codex run
commands without sandbox restrictions. This branch leaves the approval policy unset.

Stow maps `dot-codex/config.toml` to `~/.codex/config.toml` using
`--dotfiles`. Keep the source in `dot-codex`. A `.codex/config.toml` here
also loads as project settings when running Codex in this repo, which
breaks status line lookup for the duplicated MCP server.

`.local/lib/codex-status/statusline.py` is a Codex status line provider: model
and 5h / 7d limits with bars, drawn in Codex's own footer like Claude's line.

```sh
codex mcp add codex-status -- python3 -u ~/.local/lib/codex-status/statusline.py
codex features enable tui_extensions_statusline
```

Then restart Codex, open `/statusline`, choose **Choose a status line
provider** and pick **Model and limits**.

## System setup (Fedora)

Things outside `$HOME` that stow can't handle.

CLI tools:

```sh
sudo dnf install -y neovim tmux stow wl-clipboard ripgrep fd-find fzf
```

Apps:

```sh
sudo rpm --import https://packages.microsoft.com/keys/microsoft.asc
printf '%s\n' '[code]' 'name=Visual Studio Code' \
    'baseurl=https://packages.microsoft.com/yumrepos/vscode' 'enabled=1' \
    'gpgcheck=1' 'gpgkey=https://packages.microsoft.com/keys/microsoft.asc' \
    | sudo tee /etc/yum.repos.d/vscode.repo
printf '%s\n' '[throne-repo]' 'name=Throne RPM repo' \
    'baseurl=https://parhelia512.github.io/rhel' 'enabled=1' 'gpgcheck=0' \
    | sudo tee /etc/yum.repos.d/throne.repo
sudo dnf install -y firefox alacritty code throne dolphin
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install -y flathub md.obsidian.Obsidian org.telegram.desktop
```

NoMachine has no repo: download the x86_64 RPM from
<https://www.nomachine.com/download> and `sudo dnf install` it.

VS Code config and extensions (links settings/keybindings if needed, installs
missing extensions from `extensions.txt`; `--save` writes the installed ones
back to the list, `-n` is a dry run):

```sh
vscode-deploy
```

The `code` function in `.bashrc` runs `vscode-deploy --auto` first, which
deploys only when `extensions.txt` is newer than the last deploy or a config
link is broken, so after a `git pull` the next `code` brings VS Code up to date.

Kanata (input access without root, binary from GitHub releases):

```sh
sudo groupadd -f uinput
sudo usermod -aG input,uinput "$USER"
echo 'KERNEL=="uinput", MODE="0660", GROUP="uinput", OPTIONS+="static_node=uinput"' \
    | sudo tee /etc/udev/rules.d/99-uinput.rules
echo uinput | sudo tee /etc/modules-load.d/uinput.conf
sudo udevadm control --reload-rules && sudo udevadm trigger
curl -fLo /tmp/kanata.zip https://github.com/jtroo/kanata/releases/latest/download/linux-binaries-x64.zip
unzip -o /tmp/kanata.zip kanata_linux_x64 -d /tmp && install -Dm755 /tmp/kanata_linux_x64 ~/.local/bin/kanata
# re-login for the new groups, then:
systemctl --user enable --now kanata
```

## Resident Spectacle on Plasma Wayland

On Linux Mint 27, keep the APT package `kde-spectacle` installed. The helper
supports Spectacle 6.6.6 and handles the Debian epoch and package revision.
It verifies the upstream archive and applies the matching patch. APT downloads
build dependencies to a temporary directory. Bubblewrap overlays the extracted
files on /usr for the build process. No development packages are installed
on the host. Fedora 44 uses the separate 6.8.4 patch and rootless Podman.

On Mint with `libkf6guiaddons6` version `6.24.0-0ubuntu1.1`, the helper also
builds a private KGuiAddons library for the resident executable. It preserves
[Ubuntu's clipboard freeze fix](https://github.com/KDE/kguiaddons/commit/5724d86b54bc)
and backports [KDE bug 519651](https://github.com/KDE/kguiaddons/commit/fd4c6d1b7dfb).
Keep the screenshot format set to PNG. Spectacle can then reuse the encoded
bytes when a Wayland client requests the image. No global library paths change.
After a distribution update, rerun `./setup`. A different KGuiAddons package
revision triggers a rebuild using the system library when the Spectacle version
is still supported. Check the active library with
`ldd ~/.local/libexec/spectacle-warm/spectacle | grep GuiAddons`.

Run `spectacle-warm check` to test the source checksum and patch, then run
`./setup` to build and activate the user service. Use `./setup --check` to
verify the deployment. Stow manages the service overrides. A local desktop
entry points KWin to the new executable. The system executable stays in place.

Use the rectangular region shortcut (Meta+Shift+Print by default on Mint).
Spectacle stays running between selections. With one screen it also prepares
a hidden selection window. Other actions can restart the service.

Run `spectacle-warm restore` to return to on-demand activation before upgrading
Spectacle. The local binary does not track distribution updates. Use
`./setup --stock-spectacle` to skip building during an explicit install.

## KDE Plasma on Fedora 44

On the KDE device branch Stow links settings for RU/US layouts, US English
locale, the Fedora Dark theme and disabled animations.
Meta+Space switches layouts. Meta+Shift+S starts rectangular capture.

## Clipboard bridge (Wayland machines)

KWin syncs the X11 and Wayland clipboards only while an X11 window has focus,
so copies to and from `ssh -Y` sessions (and background X11 apps) get lost.
`clip-bridge` syncs text and images in both directions. `clip-x11-watch` reports
X11 clipboard changes. The bridge restores PNG screenshots when the X11 owner
disappears and uses Pillow to convert JPEG, WebP, GIF and BMP to PNG for Codex.
The remote side (`xclip` wrapper) lives on the `work-pc` branch.

```sh
sudo dnf install -y xclip wl-clipboard python3-pillow
systemctl --user enable --now clip-bridge
```

## Bluetooth headphones on several adapters

`bt-duo` is a TUI for using several Bluetooth headphones at once, spread over
several adapters (built-in + USB dongles): connect, pair on a chosen adapter,
move between adapters, per-device volume. It lists audio devices only.

Select **Both Headphones** in the KDE sound applet to play audio on all
connected Bluetooth headphones. The combined output runs in
its own PipeWire process (`bt-duo-combine.service`), so leaving a device out
of it (space in `bt-duo`) restarts only that process, not Bluetooth. Left-out
devices are kept in `~/.local/state/bt-duo/excluded`, not in git.

```sh
systemctl --user enable --now bt-duo-combine
```

## Docker workflow for Claude Code, Codex and Firefox

On Fedora, install the official Docker Engine packages and configure the
per-user daemon. The launcher connects to the rootless socket in
`$XDG_RUNTIME_DIR/docker.sock`. Setup builds both images from Ubuntu 24.04 LTS. The agents image
includes the native Linux Codex and Claude executables already installed on
this PC. The browser image installs Firefox from Mozilla’s signed APT
repository. Re-run setup after updating the CLIs or to rebuild older Fedora
images. The existing Docker volumes retain logins and browser data. Build
downloads use Docker’s normal network and require access to Docker Hub,
Ubuntu package mirrors, and packages.mozilla.org. [Fedora installation](https://docs.docker.com/engine/install/fedora/)
and [rootless prerequisites](https://docs.docker.com/engine/security/rootless/).

```sh
sudo dnf config-manager addrepo --from-repofile https://download.docker.com/linux/fedora/docker-ce.repo
sudo dnf install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-ce-rootless-extras
dockerd-rootless-setuptool.sh install
systemctl --user enable --now docker
agent-proxied --setup-docker
agent-proxied --check
agent-proxied --tui
```

Clone and push from your host terminal using your existing Git credentials.
For an existing checkout, start at the `cd` step. This branch runs Codex and
Claude directly by default. Use `agent-proxied` for Docker sessions.
Replace the example repository URL and feature branch name.

```sh
mkdir -p ~/Work
git clone git@github.com:OWNER/REPO.git ~/Work/my-project
cd ~/Work/my-project
git switch -c feature/my-change
agent-proxied codex login --device-auth   # first Codex login
agent-proxied codex         # or: agent-proxied claude, then follow the login instructions
git status --short
git diff
git add -p                  # use git add -- path/to/file for new files
git diff --cached
git commit -m "Describe the change"
git push -u origin HEAD
```

The selected checkout is mounted read-write at `/workspace`. Launching from a
subdirectory preserves that working directory. Linked worktrees also receive
their shared Git metadata. Outside Git, the current directory becomes the
workspace. Starting an agent directly from `~` mounts your entire host home
read-write at `/workspace`, including hidden files and credentials. Each
agent gets its own persistent home volume at `/home/agent`. Container UID 0
maps to the invoking host user under rootless Docker, preserving host ownership
of edits. The containers drop capabilities, use a private process namespace,
and disable SELinux container labeling to use the existing workspace and user
sockets without relabeling them. Add any project-specific build tools to the
agents stage of the Dockerfile and rebuild.

Each agent or Firefox session gets all available physical cores except one
(including its sibling threads) and the machine's usable RAM minus 1 GiB.
The launcher keeps the only core on single-core machines. Every session
launched with the same available cores leaves the same core free. RAM caps
apply independently, and swap remains available subject to host policy.
Check the calculated limits with `agent-proxied --check`. In a container,
`nproc` shows the available threads and `cat /sys/fs/cgroup/memory.max`
shows its RAM cap in bytes. Tools reading `/proc/meminfo` can show host RAM.

Rebuild both images with `agent-proxied --setup-docker` after upgrading to
the resource-aware launcher. Rootless Docker needs cgroup v2, the systemd
driver, and delegated `cpuset` and `memory` controllers. If either controller
is missing, check the delegation for `user@.service` and restart the user
Docker daemon after applying the systemd change. [Docker rootless resource limits](https://docs.docker.com/engine/security/rootless/tips/#limiting-resources)

In the picker use arrows to highlight a profile, **Enter** to set the
default for new agents, **a** to add a VLESS link, **d** to delete a saved profile, **e** to edit the timezone
and hostname, **r** to refresh, and **q** to quit. Choose an IANA timezone
once (for example, `Europe/Berlin`). Each profile gets a stable, editable
hostname and uses `en_US.UTF-8` in the container and `en-US` in Firefox.
An interactive first launch prompts for a missing timezone. Set it with
**e** before a scripted launch.

Each session starts a private host Xray process from its selected profile.
Switching the default or editing a profile only affects future Docker
sessions. The egress check measures the shared default proxy on port 2083.
Use `PROXY_PORT=2080 agent-proxied --legacy claude` for a custom listener.

**f** launches Firefox on Wayland through the highlighted exit, with its own
Xray process and Docker volume. When opening an existing proxied Firefox
profile for the first time, close its windows and choose whether to copy its
cookies, saved logins, and history. Its cache is rebuilt inside the volume.
A failed copy can be retried. Each profile runs one browser session at a time.

Containers use loopback-only networking. Their local proxy listener reaches
the host proxy through one private Unix socket. Xray credentials stay in
`~/.config/claude-pinned/` on the host. Only Firefox receives the Wayland
display socket. To use the existing host CLIs with LAN and SSH access, run
`agent-proxied --legacy claude` or `agent-proxied --legacy codex`.
`claude-proxied` remains available for existing Bubblewrap callers.

On first use the picker saves the installed first outbound as **Original**.
Import a VLESS link with raw/TCP, WebSocket, gRPC or XHTTP transport.
For an existing config the picker replaces only its first outbound and
preserves its tag. For a new installation, activating the first profile
creates an HTTP listener on 127.0.0.1:2083. The config and saved profiles
contain credentials and belong in the private `~/.config/claude-pinned/`
directory outside the repository.

Install the [Xray-core release binary](https://github.com/XTLS/Xray-core/releases)
at `~/.local/bin/xray` after verifying its checksum against the release digest.
Install the dotfiles user unit and run:

```sh
systemctl --user daemon-reload
systemctl --user enable claude-xray-proxy.service
```

The picker starts the service when activating a profile. Use
`agent-proxied --check` for a full report and a bounded egress probe.
Normal launches run only local preflight checks. Set `PROXY_PORT` to use
another local proxy for a legacy launch or a diagnostic report.

## Wayland over SSH

The Plasma setup installs the distribution's Waypipe package on Fedora and
Mint. With Waypipe on both machines, run `waypipe ssh HOST` for native Wayland
applications. Use `waypipe ssh -x HOST` to explicitly disable X11 forwarding
or `waypipe ssh -Y HOST` to also run trusted X11 clients. Only connect to
trusted hosts. Start applications in the new shell so they inherit its
`WAYLAND_DISPLAY`. Existing tmux panes can retain a previous display.

### Clipboard fix for the SSH host

Waypipe 0.11.0 can return an empty PNG when a client such as Codex disconnects
from Wayland after requesting the clipboard, then reads the transfer pipe.
The [server patch](.local/share/waypipe/clipboard.patch) keeps receiving pipe
data for up to 30 seconds after disconnect. Native Wayland transfers work
without the X11 clipboard bridge. The local client can stay stock.

On the SSH host, run one command from `~/.dotfiles` on Fedora or Mint.

```sh
./setup --waypipe-server
```

Stow links the patch. Setup installs build dependencies, verifies the source
archive, applies the patch and runs Cargo's release build and tests. Rerunning
setup with this flag skips the build when the source and patch are unchanged.
The build requires FFmpeg 7.1+ and bindgen 0.70+.

Setup installs `~/.local/bin/waypipe-clipboard` and links `~/.local/bin/waypipe`
only if that path is free. Ensure the remote SSH shell includes
`~/.local/bin` in PATH. To select the patched binary explicitly, run
`waypipe --remote-bin waypipe-clipboard ssh -x HOST` locally. To bypass it,
use `waypipe --remote-bin /usr/bin/waypipe ssh -x HOST` if installed.

To check the fix, copy a screenshot locally and paste it into Codex in the
forwarded shell. For a byte comparison, build the small reader on the host
from the repository root with Wayland development headers and wayland-protocols
installed.

```sh
xml=$(pkg-config --variable=pkgdatadir wayland-protocols)/staging/ext-data-control/ext-data-control-v1.xml
tmp=$(mktemp -d)
wayland-scanner client-header "$xml" "$tmp/dc.h"
wayland-scanner private-code "$xml" "$tmp/dc.c"
cc -I"$tmp" tests/waypipe-read-png.c "$tmp/dc.c" -lwayland-client -o "$tmp/read-png"
"$tmp/read-png" | sha256sum
```

Compare with `wl-paste -nt image/png | sha256sum` on the local machine.

## Clipboard on the SSH host

For incoming `ssh -Y` sessions, Bash saves the latest forwarded display in
`~/.cache/ssh-display`. The `xclip` wrapper uses it in SSH sessions, including
tmux panes that still have an old display. Neovim and `clip` also copy via OSC 52.
Local Wayland sessions keep their native clipboard.

Install `xclip`, `xprop`, `xauth` and `socat` on the host. The
`x11-unix-relay` helper exposes the forwarded display as a local Unix socket
so applications in network namespaces can access the client's X server.

## Obsidian

Stow links the tracked files under `~/Obsidian/.obsidian` individually.
Add new settings explicitly after checking for secrets. Existing directory
links to this checkout also work.

Only remotely-save is tracked in full; other plugins keep just their
settings, so reinstall them from Community plugins. remotely-save credentials are not in
git: set them up again in its settings.
