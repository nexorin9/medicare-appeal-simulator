# 补全脚本 - claim_appeal.sh
# 将此脚本添加到您的 shell 配置中（如 ~/.bashrc 或 ~/.zshrc）

_claim_appeal_completion() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    # 定义所有命令
    opts="strategy debate wizard examples --help --version --verbose"

    # 根据前一个参数提供补全
    case "${prev}" in
        claim_appeal|cli)
            COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
            return 0
            ;;
        strategy|debate)
            case "${cur}" in
                --*)
                    COMPREPLY=( $(compgen -W "--input --text --output --llm --rules-dir --personality --verbose --help" -- ${cur}) )
                    return 0
                    ;;
            esac
            ;;
        wizard)
            # wizard 使用交互式输入，不做文件补全
            ;;
    esac

    # 文件补全（对于 --input）
    if [[ ${cur} == -* ]]; then
        COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
    else
        COMPREPLY=( $(compgen -f ${cur}) )
    fi
}

# 注册补全函数
complete -F _claim_appeal_completion claim_appeal
