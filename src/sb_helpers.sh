# Strong Bad Email shell helpers injected when running inside StrongTerm

# If invoked via bash --rcfile, ensure system and user bashrc are sourced first
# so the user gets their real, standard Linux terminal prompt (PS1) and aliases.
if [ -n "$BASH_VERSION" ]; then
    [ -f /etc/bash.bashrc ] && . /etc/bash.bashrc
    [ -f "$HOME/.bashrc" ] && . "$HOME/.bashrc"
fi

# Ensure commands directory is on PATH
_STRONG_TERM_CMD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)/commands"
if [ -d "$_STRONG_TERM_CMD_DIR" ]; then
    case ":$PATH:" in
        *":$_STRONG_TERM_CMD_DIR:"*) ;;
        *) export PATH="$_STRONG_TERM_CMD_DIR:$PATH" ;;
    esac
fi

# Preserve the user's real terminal prompt (PS1) by default!
# Save the real PS1 so the user can switch back if they ever try `prompt_sb`.
_STRONG_TERM_REAL_PS1="$PS1"

prompt_real() {
    export PS1="$_STRONG_TERM_REAL_PS1"
}

# Optional helper if the user ever wants the cartoon's minimal `a> ` or `] ` prompt
prompt_sb() {
    if [ "${STRONG_TERM_COMPUTER:-compy386}" = "lappy486" ]; then
        PS1='\[\e]0;\w\a\]\[\e[1;37m\]] \[\e[0m\]'
    elif [ "${STRONG_TERM_COMPUTER:-compy386}" = "tandy400" ]; then
        PS1='\[\e]0;\w\a\]\[\e[1;32m\]a> \[\e[0m\]'
    else
        PS1='\[\e]0;\w\a\]\[\e[1;37m\]a> \[\e[0m\]'
    fi
}

# Easter egg wrapper for 'rm' in interactive bash sessions
rm() {
    if [ -x "$_STRONG_TERM_CMD_DIR/rm" ]; then
        "$_STRONG_TERM_CMD_DIR/rm" "$@"
    else
        command rm "$@"
    fi
}
