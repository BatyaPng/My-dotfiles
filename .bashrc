# >>> Baikal OpenCode PATH >>>
if [ -r "$HOME/.config/opencode/env.sh" ]; then
    . "$HOME/.config/opencode/env.sh"
fi
# <<< Baikal OpenCode PATH <<<
# opencode (before the interactivity guard so login shells get it too)
case ":${PATH-}:" in
  *":$HOME/.opencode/bin:"*) ;;
  *) PATH="$HOME/.opencode/bin:$PATH" ;;
esac
export PATH
# ~/.bashrc: executed by bash(1) for non-login shells.
# see /usr/share/doc/bash/examples/startup-files (in the package bash-doc)
# for examples

# If not running interactively, don't do anything
case $- in
    *i*) ;;
      *) return;;
esac

# Source global definitions (Fedora)
if [ -f /etc/bashrc ]; then
    . /etc/bashrc
fi

# don't put duplicate lines or lines starting with space in the history.
# See bash(1) for more options
HISTCONTROL=ignoreboth

# append to the history file, don't overwrite it
shopt -s histappend

# for setting history length see HISTSIZE and HISTFILESIZE in bash(1)
HISTSIZE=1000
HISTFILESIZE=2000

# check the window size after each command and, if necessary,
# update the values of LINES and COLUMNS.
shopt -s checkwinsize

# If set, the pattern "**" used in a pathname expansion context will
# match all files and zero or more directories and subdirectories.
#shopt -s globstar

# make less more friendly for non-text input files, see lesspipe(1)
[ -x /usr/bin/lesspipe ] && eval "$(SHELL=/bin/sh lesspipe)"
[ -x /usr/bin/lesspipe.sh ] && export LESSOPEN="||/usr/bin/lesspipe.sh %s"

# set variable identifying the chroot you work in (used in the prompt below)
if [ -z "${debian_chroot:-}" ] && [ -r /etc/debian_chroot ]; then
    debian_chroot=$(cat /etc/debian_chroot)
fi

# set a fancy prompt (non-color, unless we know we "want" color)
case "$TERM" in
    xterm-color|*-256color) color_prompt=yes;;
esac

# uncomment for a colored prompt, if the terminal has the capability; turned
# off by default to not distract the user: the focus in a terminal window
# should be on the output of commands, not on the prompt
#force_color_prompt=yes

if [ -n "$force_color_prompt" ]; then
    if [ -x /usr/bin/tput ] && tput setaf 1 >&/dev/null; then
	# We have color support; assume it's compliant with Ecma-48
	# (ISO/IEC-6429). (Lack of such support is extremely rare, and such
	# a case would tend to support setf rather than setaf.)
	color_prompt=yes
    else
	color_prompt=
    fi
fi

if [ "$color_prompt" = yes ]; then
    PS1='${debian_chroot:+($debian_chroot)}\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\]\$ '
else
    PS1='${debian_chroot:+($debian_chroot)}\u@\h:\w\$ '
fi
unset color_prompt force_color_prompt

# If this is an xterm set the title to user@host:dir
case "$TERM" in
xterm*|rxvt*)
    PS1="\[\e]0;${debian_chroot:+($debian_chroot)}\u@\h: \w\a\]$PS1"
    ;;
*)
    ;;
esac

# enable color support of ls and also add handy aliases
if [ -x /usr/bin/dircolors ]; then
    test -r ~/.dircolors && eval "$(dircolors -b ~/.dircolors)" || eval "$(dircolors -b)"
    alias ls='ls --color=auto'
    #alias dir='dir --color=auto'
    #alias vdir='vdir --color=auto'

    alias grep='grep --color=auto'
    alias fgrep='fgrep --color=auto'
    alias egrep='egrep --color=auto'
fi

# colored GCC warnings and errors
#export GCC_COLORS='error=01;31:warning=01;35:note=01;36:caret=01;32:locus=01:quote=01'

# some more ls aliases
alias ll='ls -alF'
alias la='ls -A'

# Add an "alert" alias for long running commands.  Use like so:
#   sleep 10; alert
alias alert='notify-send --urgency=low -i "$([ $? = 0 ] && echo terminal || echo error)" "$(history|tail -n1|sed -e '\''s/^\s*[0-9]\+\s*//;s/[;&|]\s*alert$//'\'')"'

# Alias definitions.
# You may want to put all your additions into a separate file like
# ~/.bash_aliases, instead of adding them here directly.
# See /usr/share/doc/bash-doc/examples in the bash-doc package.

if [ -f ~/.bash_aliases ]; then
    . ~/.bash_aliases
fi

# enable programmable completion features (you don't need to enable
# this, if it's already enabled in /etc/bash.bashrc and /etc/profile
# sources /etc/bash.bashrc).
if ! shopt -oq posix; then
  if [ -f /usr/share/bash-completion/bash_completion ]; then
    . /usr/share/bash-completion/bash_completion
  elif [ -f /etc/bash_completion ]; then
    . /etc/bash_completion
  fi
fi

# set brightness ext monitor
br() { ddcutil setvcp 10 "$1"; }

# pbcopy: wl-copy on Wayland (Fedora KDE), xclip on X11 (work PC, ssh -Y)
if [ -n "$WAYLAND_DISPLAY" ]; then
    alias pbcopy='wl-copy'
else
    alias pbcopy='xclip -selection clipboard'
fi

export PATH="$PATH:$HOME/Tools/Scripts"

# yazi
function y() {
	local tmp="$(mktemp -t "yazi-cwd.XXXXXX")"
	yazi "$@" --cwd-file="$tmp"
	if cwd="$(command cat -- "$tmp")" && [ -n "$cwd" ] && [ "$cwd" != "$PWD" ]; then
		builtin cd -- "$cwd"
	fi
	rm -f -- "$tmp"
}

# quartus
if [ -d "$HOME/Tools/Quartus/23.1std/quartus/bin" ]; then
    export QSYS_ROOTDIR="$HOME/Tools/Quartus/23.1std/quartus/bin"
    export PATH="$PATH:$QSYS_ROOTDIR"
fi

# git
alias g='git'

# questa license
export LM_LICENSE_FILE=$HOME/.license/questa.dat
export PATH="$PATH:$HOME/Tools/Questa/questa_fse/bin"

# lazygit
alias l='lazygit'

# obsidian (flatpak); no GPU so it works over ssh X forwarding
alias obsidian='flatpak run md.obsidian.Obsidian --disable-gpu >/dev/null 2>&1 &'

case ":${PATH-}:" in
  *":$HOME/.local/bin:"*) ;;
  *) PATH="$HOME/.local/bin:$PATH" ;;
esac
export PATH
# nvim (the work PC has it in ~/Tools/Nvim)
[ -d "$HOME/Tools/Nvim/bin" ] && export PATH="$PATH:$HOME/Tools/Nvim/bin"
export EDITOR="nvim"
export VISUAL="nvim"

# proxy
# ---- Persistent proxy toggle ----
PROXY_ADDR="127.0.0.1:2080"
PROXY_STATE_FILE="$HOME/.proxy_enabled"

_proxy_set() {
  export http_proxy="http://$PROXY_ADDR" https_proxy="http://$PROXY_ADDR"
  export all_proxy="socks5://$PROXY_ADDR" no_proxy="localhost,127.0.0.1,::1,.baikal.int"
  export HTTP_PROXY=$http_proxy HTTPS_PROXY=$https_proxy ALL_PROXY=$all_proxy NO_PROXY=$no_proxy
}

_proxy_unset() {
  unset http_proxy https_proxy all_proxy no_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY
}

proxy_on() {
  if [ "$1" = "-t" ]; then
    _proxy_set
    echo "Proxy on ($PROXY_ADDR), this session only"
    return
  fi
  touch "$PROXY_STATE_FILE"
  _proxy_set
  echo "Proxy on ($PROXY_ADDR), also for new terminals"
}

proxy_off() {
  rm -f "$PROXY_STATE_FILE"
  _proxy_unset
  echo "Proxy off, also for new terminals"
}

proxy_status() {
  if [ -f "$PROXY_STATE_FILE" ]; then echo "Proxy: ON ($PROXY_ADDR)"; else echo "Proxy: OFF"; fi
}

# dnf/apt: sudo drops the proxy env vars, so pass the proxy as an option while it's on.
# The trailing space in the sudo alias makes `sudo dnf`/`sudo apt` expand the aliases too.
alias sudo='sudo '
if command -v dnf >/dev/null; then
    alias dnf='dnf ${http_proxy:+--setopt=proxy=$http_proxy}'
elif command -v apt >/dev/null; then
    # Mint's apt wrapper rejects proxy options before upgrade.
    alias apt='${http_proxy:+/usr/bin/}apt ${http_proxy:+-o Acquire::http::Proxy="$http_proxy" -o Acquire::https::Proxy="$http_proxy"}'
fi

# VS Code: deploy the dotfiles config first if it changed (see ~/.local/bin/vscode-deploy)
code() {
  command -v vscode-deploy >/dev/null && vscode-deploy --auto
  command code "$@"
}

# rc dashboard (~/Work/run_compare): restart serve.py on 127.0.0.1:8765 and wait until it answers
rc-serve() {
  [[ -f "$HOME/Work/run_compare/serve.py" ]] || { echo "Missing ~/Work/run_compare/serve.py" >&2; return 1; }
  pkill -f 'serve.py --port 8765' && sleep 1
  (cd ~/Work/run_compare && nohup python3 ./serve.py --port 8765 > /tmp/serve8765.log 2>&1 &)
  for _ in $(seq 30); do
    curl -s --noproxy '*' -o /dev/null -m 2 http://127.0.0.1:8765/ && { echo "rc dashboard up: http://127.0.0.1:8765/"; return 0; }
    sleep 1
  done
  echo "rc dashboard did not start, see /tmp/serve8765.log" >&2; tail -5 /tmp/serve8765.log >&2; return 1
}

# Apply the saved state whenever a new terminal opens
[ -f "$PROXY_STATE_FILE" ] && _proxy_set

# Remember the forwarded X display of the latest `ssh -Y` login for ~/.local/bin/xclip
if [[ -n $SSH_CONNECTION && $DISPLAY == localhost:* && -z $TMUX ]]; then
    mkdir -p ~/.cache && printf "%s\n" "$DISPLAY" > ~/.cache/ssh-display
    [[ -x ~/.local/bin/x11-unix-relay ]] && command -v socat >/dev/null &&
        setsid -f ~/.local/bin/x11-unix-relay "$DISPLAY" $$ >/dev/null 2>&1 </dev/null
fi

_xdisp_alive() { timeout 4 xprop -display "$1" -root -len 0 RESOURCE_MANAGER >/dev/null 2>&1; }
if [[ -n $SSH_CONNECTION && -n $DISPLAY ]] && ! _xdisp_alive "$DISPLAY"; then
    _xdisp_d=$(cat ~/.cache/ssh-display 2>/dev/null)
    _xdisp_n=${_xdisp_d#localhost:}; _xdisp_n=${_xdisp_n%%.*}
    if [[ $_xdisp_n =~ ^[0-9]+$ && -S /tmp/.X11-unix/X$((_xdisp_n + 100)) ]] && _xdisp_alive ":$((_xdisp_n + 100))"; then
        DISPLAY=":$((_xdisp_n + 100))"
    elif [[ -n $_xdisp_d && $_xdisp_d != "$DISPLAY" ]] && _xdisp_alive "$_xdisp_d"; then
        DISPLAY="$_xdisp_d"
    else
        for _xdisp_c in :1 :0; do
            _xdisp_alive "$_xdisp_c" && { DISPLAY="$_xdisp_c"; break; }
        done
    fi
    export DISPLAY
    unset _xdisp_d _xdisp_n _xdisp_c
fi
unset -f _xdisp_alive

# rc and davsh target the alma38 container (alma38 migration S5)
export DAVSH_TARGET=alma38
export PATH=$HOME/.local/opt/node/bin:$PATH
# Lima BEGIN
# Make sure iptables and mount.fuse3 are available
PATH="$PATH:/usr/sbin:/sbin"
export PATH
# Lima END


# Added by Antigravity CLI installer
export PATH="/home/baikal.int/o.berezin/.local/bin:$PATH"
