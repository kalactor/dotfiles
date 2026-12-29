#
# ~/.zshrc
#

# History
HISTFILE="$HOME/.zsh_history"
HISTSIZE=50000
SAVEHIST=50000
setopt HIST_IGNORE_DUPS HIST_IGNORE_SPACE HIST_REDUCE_BLANKS
setopt SHARE_HISTORY EXTENDED_HISTORY HIST_VERIFY HIST_FCNTL_LOCK
setopt NO_BEEP INTERACTIVE_COMMENTS NO_FLOW_CONTROL
setopt AUTO_CD AUTO_PUSHD PUSHD_IGNORE_DUPS PUSHD_SILENT

# zsh links "main" to the viins keymap whenever EDITOR/VISUAL contains "vi"
# (ours are set to vim in .zshenv).  Force the emacs bindings bash used.
bindkey -e

# kitty sends ^H for Ctrl+Backspace and CSI 1;5D/C for Ctrl+Left/Right.
bindkey '^H' backward-kill-word
bindkey '^[[1;5D' backward-word
bindkey '^[[1;5C' forward-word
# Delete deletes the character under the cursor; Ctrl+Delete kills the next
# word.  kitty encodes them as CSI 3~ and CSI 3;5~.
bindkey '^[[3~' delete-char
bindkey '^[[3;5~' kill-word
# Alt+arrows are unbound by default; use them for word movement too.
bindkey '^[[1;3D' backward-word
bindkey '^[[1;3C' forward-word
# Alt+Delete mirrors Alt+Backspace for the next word.
bindkey '^[[3;3~' kill-word

# Completion
zmodload zsh/complist
autoload -Uz compinit
cache_dir="${XDG_CACHE_HOME:-$HOME/.cache}/zsh"
mkdir -p "$cache_dir"
compinit -d "$cache_dir/zcompdump-$ZSH_VERSION"
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|=*' 'l:|=* r:|=*'
zstyle ':completion:*' use-cache on
zstyle ':completion:*' cache-path "$cache_dir/zcompcache"
setopt AUTO_MENU COMPLETE_IN_WORD ALWAYS_TO_END

# Aliases
alias ls='eza --icons --group-directories-first'
alias grep='grep --color=auto'
alias ll='eza -lh --icons --group-directories-first'
alias la='eza -lah --icons --group-directories-first'
alias lt='eza --tree --level=2 --icons'
alias csv='csvlens'

# fnm
if command -v fnm >/dev/null 2>&1; then
  eval "$(fnm env --use-on-cd --shell zsh)"
fi

# Kiro shell integration
if [[ "$TERM_PROGRAM" == "kiro" ]] && command -v kiro >/dev/null 2>&1; then
  source "$(kiro --locate-shell-integration-path zsh)"
fi

# Minimal system summary once per kitty window (not in nested shells)
if [[ -n "$KITTY_WINDOW_ID" && "$RICE_FASTFETCH_SHOWN" != "$KITTY_WINDOW_ID" ]] \
   && command -v fastfetch >/dev/null 2>&1; then
  export RICE_FASTFETCH_SHOWN="$KITTY_WINDOW_ID"
  if (( ${COLUMNS:-80} >= 76 && ${LINES:-24} >= 18 )) && [[ -r ~/.cache/rice/fastfetch.jsonc ]]; then
    fastfetch -c ~/.cache/rice/fastfetch.jsonc
  else
    fastfetch -c ~/.config/fastfetch/terminal-startup-config.jsonc
  fi
fi

# Fish-like autosuggestions and history search.  The plugin enables async
# mode itself on zsh >= 5.0.8.
ZSH_AUTOSUGGEST_STRATEGY=(history completion)
source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh

source /usr/share/zsh/plugins/zsh-history-substring-search/zsh-history-substring-search.zsh
bindkey '^[[A' history-substring-search-up
bindkey '^[[B' history-substring-search-down
bindkey '^P' history-substring-search-up
bindkey '^N' history-substring-search-down

# Prompt, directory jumping and fuzzy history
if command -v starship >/dev/null 2>&1; then
  eval "$(starship init zsh)"
fi
if command -v zoxide >/dev/null 2>&1; then
  eval "$(zoxide init zsh)"
fi
if [[ -t 0 ]] && command -v fzf >/dev/null 2>&1; then
  eval "$(fzf --zsh)"
fi

# Syntax highlighting must load last.  The generated file comes after it so
# its styles replace the plugin defaults.
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
[[ -r "$HOME/.cache/rice/zsh-colors.zsh" ]] && source "$HOME/.cache/rice/zsh-colors.zsh"

# bun completions
[ -s "/home/amit/.bun/_bun" ] && source "/home/amit/.bun/_bun"

# bun
export BUN_INSTALL="$HOME/.bun"
export PATH="$BUN_INSTALL/bin:$PATH"
