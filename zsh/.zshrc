#!/usr/bin/env zsh
# =====================================================
# ShadowHarvy's Optimized Zsh Configuration v2.0
# Fast, safe, lazy-loaded, and portable across Linux/macOS
# Tip: Run `ZSH_DEBUGRC=1 zsh -i -c exit` to profile startup
#      Run `ZSH_NO_BANNER=1 zsh` to skip the splash banner
# =====================================================

# --- 1. Optional Startup Profiler ---
[[ -n "${ZSH_DEBUGRC:-}" ]] && zmodload zsh/zprof

# --- 2. Environment Variables ---
export ZDOTDIR="${ZDOTDIR:-$HOME}"
export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
export XDG_DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$HOME/.cache}"

if (( $+commands[nvim] )); then
  export EDITOR="nvim"
  export VISUAL="nvim"
elif (( $+commands[vim] )); then
  export EDITOR="vim"
  export VISUAL="vim"
else
  export EDITOR="nano"
  export VISUAL="nano"
fi

# Path Configuration (deduplicated; only prepend existing directories)
typeset -U path fpath
for _dir in \
  "$HOME/git/conf/scripts/bin" \
  "$HOME/bin" \
  "$HOME/.local/bin" \
  "$HOME/.lmstudio/bin"
do
  [[ -d "$_dir" ]] && path=("$_dir" $path)
done
unset _dir

# Optional local env & Homebrew (auto-detects standard locations safely)
[[ -f "$HOME/.local/bin/env" ]] && source "$HOME/.local/bin/env"
for _brew in /opt/brew/bin/brew /home/linuxbrew/.linuxbrew/bin/brew /opt/homebrew/bin/brew; do
  if [[ -x "$_brew" ]]; then
    eval "$("$_brew" shellenv)"
    break
  fi
done
unset _brew

# --- 3. Shell Options & History ---
HISTFILE="$ZDOTDIR/.zsh_history"
HISTSIZE=50000
SAVEHIST=50000
setopt EXTENDED_HISTORY        # Record command timestamps & duration
setopt APPEND_HISTORY          # Append instead of overwriting history
setopt SHARE_HISTORY           # Share history across open sessions
setopt HIST_IGNORE_ALL_DUPS    # Remove older duplicate entries
setopt HIST_FIND_NO_DUPS       # Don't show duplicates when searching
setopt HIST_SAVE_NO_DUPS       # Don't write duplicates to history file
setopt HIST_IGNORE_SPACE       # Commands prefixed with space stay private
setopt HIST_REDUCE_BLANKS      # Trim superfluous whitespace
setopt AUTO_CD                 # Type directory name to cd into it
setopt AUTO_PUSHD              # Make cd push old dir onto dir stack
setopt PUSHD_IGNORE_DUPS       # No duplicate dirs in stack
setopt PUSHD_SILENT            # Don't print dir stack after pushd/popd
setopt COMPLETE_IN_WORD        # Complete from both ends of a word
setopt ALWAYS_TO_END           # Move cursor to end of completed word
setopt INTERACTIVE_COMMENTS    # Allow # comments in interactive commands
setopt NO_BEEP                 # Silence is golden

# --- 4. Completion System (Cached Once Per Day) ---
autoload -Uz compinit add-zsh-hook edit-command-line
zmodload zsh/complist

_zcomp_dir="$XDG_CACHE_HOME/zsh"
_zcomp_dump="$_zcomp_dir/zcompdump-${ZSH_VERSION}"
[[ -d "$_zcomp_dir" ]] || mkdir -p "$_zcomp_dir"

# Array glob with (N.mh+24) works properly (glob qualifiers do not expand inside [[ ]])
typeset -a _stale_dump=( "$_zcomp_dump"(N.mh+24) )
if [[ ! -f "$_zcomp_dump" ]] || (( ${#_stale_dump} )); then
  compinit -d "$_zcomp_dump"
  # Compile zcompdump in background for faster future loads
  { [[ -s "$_zcomp_dump" && ( ! -s "${_zcomp_dump}.zwc" || "$_zcomp_dump" -nt "${_zcomp_dump}.zwc" ) ]] && zcompile "$_zcomp_dump" } &!
else
  compinit -C -d "$_zcomp_dump"
fi
unset _zcomp_dir _zcomp_dump _stale_dump

zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|[._-]=* r:|=*' 'l:|=* r:|=*'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"
zstyle ':completion:*' use-cache on
zstyle ':completion:*' cache-path "$XDG_CACHE_HOME/zsh/zcompcache"
zstyle ':completion:*:descriptions' format '%F{yellow}-- %d --%f'
zstyle ':completion:*:warnings' format '%F{red}-- no matches found --%f'
zstyle ':completion:*' group-name ''

# --- 5. Interactive CLI Tools & Lazy-Loaded NVM ---
# FZF (supports fzf >= 0.48 `--zsh` and older distro script paths)
if (( $+commands[fzf] )); then
  if fzf --zsh >/dev/null 2>&1; then
    source <(fzf --zsh)
  else
    [[ -f /usr/share/fzf/key-bindings.zsh ]] && source /usr/share/fzf/key-bindings.zsh
    [[ -f /usr/share/fzf/completion.zsh ]]   && source /usr/share/fzf/completion.zsh
  fi
  if (( $+commands[fd] )); then
    export FZF_DEFAULT_COMMAND='fd --type f --hidden --follow --exclude .git'
    export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
  fi
fi

# Zoxide
if (( $+commands[zoxide] )); then
  eval "$(zoxide init zsh --cmd cd)"
fi

# Lazy-load NVM so shell startup doesn't pay the ~400ms nvm.sh penalty
export NVM_DIR="$HOME/.nvm"
if [[ -s "$NVM_DIR/nvm.sh" ]]; then
  _load_nvm() {
    unset -f nvm node npm npx yarn pnpm _load_nvm 2>/dev/null
    source "$NVM_DIR/nvm.sh"
  }
  for _nvm_cmd in nvm node npm npx yarn pnpm; do
    eval "${_nvm_cmd}() { _load_nvm && ${_nvm_cmd} \"\$@\"; }"
  done
  unset _nvm_cmd
fi

# --- 6. Oh My Posh Prompt (Offline-Safe Auto-Fetch) ---
if (( $+commands[oh-my-posh] )); then
  _omp_url="https://raw.githubusercontent.com/JanDeDobbeleer/oh-my-posh/main/themes/devious-diamonds.omp.yaml"
  _omp_cfg="$XDG_CONFIG_HOME/oh-my-posh/themes/devious-diamonds.omp.yaml"

  if [[ ! -f "$_omp_cfg" ]] && (( $+commands[curl] )); then
    mkdir -p "${_omp_cfg:h}"
    curl -fsSL --connect-timeout 2 --max-time 4 "$_omp_url" -o "$_omp_cfg" 2>/dev/null || rm -f "$_omp_cfg"
  fi

  if [[ -f "$_omp_cfg" ]]; then
    eval "$(oh-my-posh init zsh --config "$_omp_cfg")"
  else
    eval "$(oh-my-posh init zsh)"
  fi
  unset _omp_url _omp_cfg
else
  autoload -Uz promptinit && promptinit && prompt adam1
fi

# --- 7. Throttled Async Git Status Checker ---
# Non-blocking check when entering a git repo (throttled to once per 5 min per repo,
# never prompts for credentials, and only alerts when action is needed unless verbose).
_check_git_updates() {
  local repo_root
  repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || return 0

  local cache_dir="$XDG_CACHE_HOME/zsh/git-fetch"
  [[ -d "$cache_dir" ]] || mkdir -p "$cache_dir"
  local stamp="$cache_dir/${repo_root//\//_}"

  # Skip fetching the same repo more than once every 5 minutes
  typeset -a _recent=( "$stamp"(N.mm-5) )
  (( ${#_recent} )) && return 0
  touch "$stamp"

  {
    GIT_TERMINAL_PROMPT=0 \
    GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-ssh -o BatchMode=yes -o ConnectTimeout=3}" \
    git -C "$repo_root" fetch --quiet &>/dev/null || return 0

    local local_ref remote_ref base_ref
    local_ref="$(git -C "$repo_root" rev-parse @ 2>/dev/null)" || return 0
    remote_ref="$(git -C "$repo_root" rev-parse '@{u}' 2>/dev/null)" || return 0
    base_ref="$(git -C "$repo_root" merge-base @ '@{u}' 2>/dev/null)" || return 0

    if [[ "$local_ref" == "$remote_ref" ]]; then
      [[ -n "${ZSH_GIT_CHECK_VERBOSE:-}" ]] && print -P "%F{green}Git (${repo_root:t}): ✔ Up to date.%f"
    elif [[ "$local_ref" == "$base_ref" ]]; then
      print -P "%F{blue}Git (${repo_root:t}): ⇩ Updates available (git pull).%f"
    elif [[ "$remote_ref" == "$base_ref" ]]; then
      print -P "%F{yellow}Git (${repo_root:t}): ⇧ Unpushed commits (git push).%f"
    else
      print -P "%F{red}Git (${repo_root:t}): ⚠ Branch has diverged.%f"
    fi
  } &!
}

add-zsh-hook chpwd _check_git_updates
[[ -o interactive ]] && _check_git_updates

# --- 8. Startup Banner (Daily ScreenFX + Fastfetch + Holiday Dashboard) ---
_run_screenfx() {
  local sfx_script=""
  for _p in "$HOME/bin/screenfx.sh" "$HOME/git/conf/scripts/bin/screenfx.sh"; do
    [[ -f "$_p" ]] && { sfx_script="$_p"; break; }
  done
  [[ -n "$sfx_script" ]] || return 0

  local timestamp_file="$XDG_CACHE_HOME/zsh/screenfx_timestamp"
  [[ -d "${timestamp_file:h}" ]] || mkdir -p "${timestamp_file:h}"

  # Valid Zsh glob qualifier: .mh-24 = modified less than 24 hours ago
  typeset -a _fresh=( "$timestamp_file"(N.mh-24) )
  (( ${#_fresh} )) && return 0

  source "$sfx_script"

  if (( ${#SCREENFX_STYLES[@]} > 0 )); then
    local -a _styles=( "${(@)SCREENFX_STYLES:#static}" )
    if (( ${#_styles[@]} > 0 )); then
      local -i _idx=$(( (RANDOM % ${#_styles[@]}) + 1 ))
      export SCREENFX_STYLE="${_styles[_idx]}"
    fi
  fi

  local -a _screen_files=( "$HOME/git/conf"/screen*.txt(N) )
  if (( ${#_screen_files[@]} > 0 )); then
    local -i _screen_idx=$(( (RANDOM % ${#_screen_files[@]}) + 1 ))
    screenfx::show "${_screen_files[_screen_idx]}"
  fi

  touch "$timestamp_file"
}

_show_banner() {
  [[ "${TERM:-dumb}" == "dumb" ]] && return 0

  # 1. Daily ScreenFX splash
  _run_screenfx

  # 2. System info (Pokemon + Fastfetch)
  if (( $+commands[pokemon-colorscripts] )) && (( $+commands[fastfetch] )) && [[ -f "$HOME/.config/fastfetch/config-pokemon.jsonc" ]]; then
    pokemon-colorscripts --no-title -s -r | \
      fastfetch -c "$HOME/.config/fastfetch/config-pokemon.jsonc" --logo-type file-raw --logo-height 10 --logo-width 5 --logo -
  elif (( $+commands[fastfetch] )); then
    fastfetch
  else
    print -P "%F{cyan}🚀 Welcome back, ShadowHarvy.%f"
  fi

  # 3. Holiday Dashboard (fast timeout so startup never stalls offline)
  local dash=""
  for _d in "$HOME/bin/holiday_dashboard.py" "$HOME/git/conf/scripts/bin/holiday_dashboard.py"; do
    [[ -f "$_d" ]] && { dash="$_d"; break; }
  done
  if [[ -n "$dash" ]]; then
    print ""
    if (( $+commands[python3] )); then
      python3 "$dash" --timeout 1.0
    elif (( $+commands[uv] )); then
      uv run "$dash" --timeout 1.0
    fi
  fi
}

[[ -o interactive && -z "${ZSH_NO_BANNER:-}" ]] && _show_banner

# --- 9. Aliases (Safely Guarded) ---
if (( $+commands[eza] )); then
  alias ls='eza --icons --group-directories-first'
  alias ll='eza -la --icons --group-directories-first --git'
  alias lt='eza --tree --level=2 --icons'
else
  alias ll='ls -lah --color=auto'
fi
(( $+commands[rg] ))  && alias grep='rg'
(( $+commands[bat] )) && alias cat='bat'
[[ -x "$HOME/bin/zsh_maintain.sh" ]] && alias updateall="$HOME/bin/zsh_maintain.sh"

[[ -f "$HOME/.aliases" ]] && source "$HOME/.aliases"
for _alias_file in "$HOME/.aliases.d"/*.aliases(N); do
  [[ -f "$_alias_file" ]] && source "$_alias_file"
done
unset _alias_file

# --- 10. Keybindings (Emacs + History Prefix Search + Word Jumps) ---
bindkey -e
zle -N edit-command-line
bindkey '^X^E' edit-command-line

# Prefix-aware Up/Down history search (type `git ` then press Up!)
autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search
bindkey '^[[B' down-line-or-beginning-search
[[ -n "${terminfo[kcuu1]:-}" ]] && bindkey "${terminfo[kcuu1]}" up-line-or-beginning-search
[[ -n "${terminfo[kcud1]:-}" ]] && bindkey "${terminfo[kcud1]}" down-line-or-beginning-search

# Navigation keys (Home, End, Delete, Shift+Tab, Ctrl+Left/Right)
bindkey '^[[H'   beginning-of-line
bindkey '^[[F'   end-of-line
bindkey '^[[3~'  delete-char
bindkey '^[[Z'   reverse-menu-complete
bindkey '^[[1;5C' forward-word
bindkey '^[[1;5D' backward-word
bindkey '^[[5C'   forward-word
bindkey '^[[5D'   backward-word

# --- 11. Optional Zsh Plugins (Autosuggestions & Syntax Highlighting) ---
# Syntax highlighting MUST be sourced near the end of .zshrc
for _plug in \
  /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh \
  /opt/homebrew/share/zsh-autosuggestions/zsh-autosuggestions.zsh
do
  [[ -f "$_plug" ]] && { source "$_plug"; break; }
done
for _plug in \
  /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh \
  /opt/homebrew/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
do
  [[ -f "$_plug" ]] && { source "$_plug"; break; }
done
unset _plug

# --- 12. External Integrations & Local Overrides ---
[[ -f "$HOME/.config/nvim-Lazyman/.lazymanrc" ]]  && source "$HOME/.config/nvim-Lazyman/.lazymanrc"
[[ -f "$HOME/.config/nvim-Lazyman/.nvimsbind" ]]  && source "$HOME/.config/nvim-Lazyman/.nvimsbind"
[[ -f "$HOME/.zshrc.local" ]]                     && source "$HOME/.zshrc.local"

# Print startup profiling report when ZSH_DEBUGRC=1
[[ -n "${ZSH_DEBUGRC:-}" ]] && zprof
