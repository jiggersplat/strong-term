# Strong Bad Email shell helpers injected when running inside StrongTerm

# If invoked via bash --rcfile, ensure system and user bashrc are sourced first
if [ -n "$BASH_VERSION" ]; then
    [ -f /etc/bash.bashrc ] && . /etc/bash.bashrc
    [ -f "$HOME/.bashrc" ] && . "$HOME/.bashrc"
fi

# Ensure commands directory is on PATH
_SB_CMD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)/commands"
if [ -d "$_SB_CMD_DIR" ]; then
    case ":$PATH:" in
        *":$_SB_CMD_DIR:"*) ;;
        *) export PATH="$_SB_CMD_DIR:$PATH" ;;
    esac
fi
unset _SB_CMD_DIR

sbemail() {
    printf "\033[1;32m================================================\033[0m\n"
    printf "\033[1;33m  [ SBEMAIL: HOW DO YOU TYPE WITH BOXING GLOVES? ]\033[0m\n"
    printf "\033[1;32m================================================\033[0m\n"
    printf "Dear Strong Bad,\nHow do you type with boxing gloves on?\nYour pal,\nSome Guy\n\n"
    printf "STRONG BAD: Look, I told you a million times! These are my hands!\n"
    printf "Wait... DELETED! BALETED! DELTEATED!\n"
    printf "\033[1;32m================================================\033[0m\n"
}

trogdor() {
    printf "\033[1;32m"
    printf "                  ___\n"
    printf "               .-'   \`'.\n"
    printf "              /         \\\n"
    printf "              |         ;\n"
    printf "              |         |           ___.--,\n"
    printf "     _.._     |0) ~ (0) |    _.---'\`__.-( (_.\n"
    printf "  __.--'\`_.. '.__.\\    '--. \\_.-' ,.--'\`     \`\"\"\`\n"
    printf " ( ,.--'\`   ',__ /./;   ;, '.__.'\`    __\n"
    printf " _\`) )  .---.__.' / |   |\\   \\__..--\"\"  \"\"\"--.,_\n"
    printf "\`---' .'.''-._.-'\`_./  /\\ '.  \\ _.-~~~\`\`\`\`~~~-._\`-.__.'\n"
    printf "  T R O G D O R   T H E   B U R N I N A T O R !\n"
    printf "  Burninating the countryside! Burninating the peasants!\033[0m\n"
}

deleted() {
    printf "\033[1;31m\n  [ D E L E T E D ! ] -- BALETED! DELORTED! DELTEATED!\033[0m\n\n"
}
