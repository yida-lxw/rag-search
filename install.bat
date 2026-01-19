@echo off
REM RAG检索系统安装脚本 (Windows)

echo ==================================
echo RAG检索系统 - 自动安装脚本
echo ==================================

REM 检查Python版本
echo.
echo 检查Python版本...
python --version
if %errorlevel% neq 0 (
    echo 错误: 未找到Python
    echo 请先安装Python 3.10
    pause
    exit /b 1
)

REM 检查虚拟环境
echo.
if defined CONDA_DEFAULT_ENV (
    echo 检测到Conda虚拟环境: %CONDA_DEFAULT_ENV%
) else if defined VIRTUAL_ENV (
    echo 检测到虚拟环境: %VIRTUAL_ENV%
) else (
    echo 警告: 未检测到虚拟环境
    echo 建议先创建虚拟环境:
    echo   conda create -n rag-search python=3.10 -y
    echo   conda activate rag-search
    echo.
    set /p continue="是否继续安装? (y/n): "
    if /i not "%continue%"=="y" exit /b 1
)

REM 安装依赖
echo.
echo 安装Python依赖...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo 依赖安装失败
    pause
    exit /b 1
)
echo 依赖安装成功

REM 创建必要的目录
echo.
echo 创建必要的目录...
if not exist "data" mkdir data
if not exist "logs" mkdir logs
if not exist "output" mkdir output
echo 目录创建完成

REM 检查配置文件
echo.
echo 检查配置文件...
if not exist "config\config.yaml" (
    echo 配置文件不存在，从示例复制...
    copy "config\config.yaml.example" "config\config.yaml"
    echo 已创建配置文件: config\config.yaml
    echo 警告: 请编辑 config\config.yaml 并设置你的API密钥
) else (
    echo 配置文件已存在
)

REM 运行测试
echo.
set /p run_tests="是否运行单元测试? (y/n): "
if /i "%run_tests%"=="y" (
    echo 运行单元测试...
    pytest tests/ -v
)

REM 完成
echo.
echo ==================================
echo 安装完成！
echo ==================================
echo.
echo 下一步:
echo 1. 编辑配置文件: config\config.yaml
echo 2. 设置LLM API密钥
echo 3. 构建索引: python main.py build --excel .\test.xlsx
echo 4. 执行查询: python main.py search --query "你的查询"
echo.
echo 查看快速开始指南: QUICKSTART.md
echo 查看完整文档: README.md
echo.
pause
