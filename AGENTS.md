# Dotfiles deployment

Use `stow .` for every configuration file, script and user unit that can be linked.
Mirror the destination under the repository root. Keep machine-specific settings
on the device branch and shared settings on main. Never duplicate stowed values
in setup commands. Use setup only for tasks Stow cannot perform, such as package
installation, builds, conflict backups and service activation. Keep credentials,
host identifiers and generated state out of shared configs. Test a fresh install
and a second run in an isolated home.

Main is shared by Linux Mint (work-pc) and Fedora (pc and laptop).
Keep bare `stow .` safe for Mint. Keep the desktop exclusions in the shared
and work-pc Stow ignore files. Enable Plasma settings on KDE device branches.
Detect the OS before package operations. Never assume DNF or a Plasma session.
