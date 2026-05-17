#!/bin/bash

# 毕设论文修改助手启动脚本

echo "正在启动毕设论文修改助手..."

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python"
    exit 1
fi

# 检查依赖是否安装
if ! python3 -c "import docx" 2>/dev/null; then
    echo "正在安装依赖..."
    pip3 install -r requirements.txt
fi

# 尝试运行GUI版本，失败则运行命令行版本
echo "尝试启动图形界面..."
python3 main.py 2>/dev/null

if [ $? -ne 0 ]; then
    echo "图形界面启动失败，使用命令行版本..."
    python3 cli.py
fi
