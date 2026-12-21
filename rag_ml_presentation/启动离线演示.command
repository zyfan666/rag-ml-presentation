#!/bin/zsh
set -eu
cd "$(dirname "$0")"
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
for py in .venv/bin/python ../.venv/bin/python; do
    if [[ -x "$py" ]]; then
        exec "$py" -m streamlit run demo/app.py --server.headless=false
    fi
done
echo "请先按 README.md 安装依赖并预热模型。"
read -r "?按回车关闭"
