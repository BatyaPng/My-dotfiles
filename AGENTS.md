# Dotfiles deployment

Use English for scripts, documentation, comments, tests and user-facing messages.
Preserve localized values in individual configuration files.

Use `stow .` for every configuration file, script and user unit that can be linked.
Mirror the destination under the repository root. Keep machine-specific settings
on the device branch and shared settings on main. Never duplicate stowed values
in setup commands. Use setup only for tasks Stow cannot perform, such as package
installation, builds, conflict backups and service activation. Keep credentials,
host identifiers and generated state out of shared configs. Test a fresh install
and a second run in an isolated home.

Main is shared by Linux Mint (work-pc) and Fedora (pc and laptop).
Keep bare `stow .` desktop-neutral on main. Both laptop and work-pc use KDE
Plasma on Wayland. Select desktop settings independently of the OS. On work-pc
preserve the local keyboard shortcuts, panel layout and custom tool paths.
Use APT on Mint. Keep the distribution Spectacle package installed on both
systems. Build resident Spectacle 6.6.6 on Mint and 6.8.4 on Fedora when
the installed version matches the corresponding patch.
