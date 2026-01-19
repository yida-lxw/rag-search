#!/bin/bash

# RAG检索系统安装脚本

echo "=================================="
echo "RAG检索系统 - 自动安装脚本"
echo "=================================="

# 检查Python版本
echo ""
echo "检查Python版本..."
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "当前Python版本: $python_version"

# 检查是否在虚拟环境中
if [[ "$VIRTUAL_ENV" != "" ]] || [[ "$CONDA_DEFAULT_ENV" != "" ]]; then
    echo "✓ 检测到虚拟环境"
else
    echo "⚠ 警告: 未检测到虚拟环境"
    echo "建议先创建虚拟环境:"
    echo "  conda create -n rag-search python=3.10 -y"
    echo "  conda activate rag-search"
    read -p "是否继续安装? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 安装依赖
echo ""
echo "安装Python依赖..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ 依赖安装成功"
else
    echo "✗ 依赖安装失败"
    exit 1
fi

# 创建必要的目录
echo ""
echo "创建必要的目录..."
mkdir -p data logs output

# 检查配置文件
echo ""
echo "检查配置文件..."
if [ ! -f "config/config.yaml" ]; then
    echo "⚠ 配置文件不存在，从示例复制..."
    cp config/config.yaml.example config/config.yaml
    echo "✓ 已创建配置文件: config/config.yaml"
    echo "⚠ 请编辑 config/config.yaml 并设置你的API密钥"
else
    echo "✓ 配置文件已存在"
fi

# 运行测试
echo ""
read -p "是否运行单元测试? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "运行单元测试..."
    pytest tests/ -v
fi

# 完成
echo ""
echo "=================================="
echo "安装完成！"
echo "=================================="
echo ""
echo "下一步:"
echo "1. 编辑配置文件: config/config.yaml"
echo "2. 设置LLM API密钥"
echo "3. 构建索引: python main.py build --excel ./test.xlsx"
echo "4. 执行查询: python main.py search --query '你的查询'"
echo ""
echo "查看快速开始指南: QUICKSTART.md"
echo "查看完整文档: README.md"
echo ""
