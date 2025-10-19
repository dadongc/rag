#!/bin/bash

# RAG订阅系统启动脚本

echo "🚀 启动RAG订阅系统"
echo "=================="

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装"
    exit 1
fi

# 检查虚拟环境
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "⚠️  建议在虚拟环境中运行"
    echo "创建虚拟环境: python3 -m venv venv"
    echo "激活虚拟环境: source venv/bin/activate"
fi

# 检查依赖
echo "📦 检查依赖包..."
if ! pip show flask > /dev/null 2>&1; then
    echo "📥 安装依赖包..."
    pip install -r requirements.txt
fi

# 检查环境变量文件
if [ ! -f .env ]; then
    echo "⚙️  创建环境变量文件..."
    cp .env.example .env
    echo "✏️  请编辑 .env 文件配置您的参数"
fi

# 创建密钥目录
if [ ! -d keys ]; then
    echo "🔐 创建密钥目录..."
    mkdir keys
    echo "💡 请将支付密钥文件放入 keys/ 目录"
fi

# 启动系统
echo "🌟 启动系统..."
python3 run.py