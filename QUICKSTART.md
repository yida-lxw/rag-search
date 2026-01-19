# 快速开始指南

本指南将帮助你快速上手RAG检索系统。

## 前置要求

- Python 3.10
- Conda（推荐）或 virtualenv
- 至少8GB RAM
- （可选）NVIDIA GPU用于加速

## 步骤1: 环境准备

### 创建虚拟环境

```bash
conda create -n rag-search python=3.10 -y
conda activate rag-search
```

### 安装依赖

```bash
pip install -r requirements.txt
```

## 步骤2: 配置

### 复制配置文件

```bash
cp config/config.yaml.example config/config.yaml
```

### 编辑配置文件

打开 `config/config.yaml`，修改以下配置：

```yaml
llm:
  api_key: "your-real-api-key-here"  # 替换为你的真实API密钥
  base_url: "https://api.openai.com/v1"
  model: "gpt-3.5-turbo"
```

**支持的LLM服务：**

- OpenAI API
- DeepSeek API
- 其他兼容OpenAI API格式的服务

**DeepSeek配置示例：**

```yaml
llm:
  api_key: "your-deepseek-api-key"
  base_url: "https://api.deepseek.com/v1"
  model: "deepseek-chat"
```

## 步骤3: 准备数据

将你的Excel文件放在项目根目录或 `data/` 目录下。

**Excel文件格式要求：**

必需字段：

- `GID`: 全局唯一标识符
- `stdNumber`: 标准编号
- `CnName`: 标准名称
- `Range`: 标准范围和内容

可选字段：

- `CCS`: 中国标准分类号
- `ICS`: 国际标准分类号
- `IssueDate`: 发布日期
- `ImplementDate`: 实施日期

## 步骤4: 构建索引

```bash
python main.py build --excel ./test.xlsx
```

**首次运行说明：**

- 会自动下载所需的模型文件（约2-3GB）
- 下载位置：`~/.cache/huggingface/`
- 需要稳定的网络连接

**预计时间：**

- 模型下载：5-15分钟（取决于网速）
- 索引构建：1-5分钟（取决于数据量）

## 步骤5: 执行查询

### 使用LLM生成答案

```bash
python main.py search --query "检验项目范围包含双截断和排放密封试验的标准是哪个？"
```

### 不使用LLM（仅检索）

```bash
python main.py search --query "阀门检验标准" --no-llm
```

## 步骤6: 查看结果

系统会输出：

- 符合条件的标准GID列表
- 相关度分数
- LLM生成的解释（如果使用LLM）

**示例输出：**

```
==================================================
查询: 检验项目范围包含双截断和排放密封试验的标准是哪个？
==================================================

符合条件的标准GID: ['GID001', 'GID002']

共找到 2 个标准
==================================================
```

## 运行示例脚本

我们提供了一个交互式示例脚本：

```bash
python example.py
```

选择要运行的示例：

1. 构建索引
2. 使用LLM进行检索
3. 不使用LLM进行检索
4. 批量查询
5. 运行所有示例

## 常见问题

### Q1: 模型下载失败

**解决方案：**

- 检查网络连接
- 使用镜像源：
  ```bash
  export HF_ENDPOINT=https://hf-mirror.com
  ```

### Q2: 内存不足

**解决方案：**

- 减小 `batch_size`（在config.yaml中）
- 关闭重排序功能：
  ```yaml
  reranker:
    use_reranker: false
  ```

### Q3: GPU加速

**启用GPU：**

- 安装CUDA版本的PyTorch
- 系统会自动使用GPU

### Q4: API调用失败

**检查项：**

- API密钥是否正确
- base_url是否正确
- 网络是否可以访问API服务
- API账户是否有余额

## 性能优化

### 提高准确率

1. 增加候选结果数：
   ```yaml
   retrieval:
     candidate_k: 50  # 默认30
   ```

2. 启用重排序：
   ```yaml
   reranker:
     use_reranker: true
   ```

3. 调整融合权重：
   ```yaml
   retrieval:
     vector_weight: 0.7  # 增加语义检索权重
     bm25_weight: 0.3
   ```

### 提高速度

1. 减少候选结果数：
   ```yaml
   retrieval:
     candidate_k: 20
   ```

2. 禁用重排序：
   ```yaml
   reranker:
     use_reranker: false
   ```

3. 使用更快的模型：
   ```yaml
   embedding:
     model_name: "BAAI/bge-base-zh-v1.5"  # 更小更快
   ```

## 下一步

- 阅读 [README.md](README.md) 了解更多功能
- 查看 [配置说明](README.md#配置说明) 自定义系统
- 运行单元测试：`pytest tests/ -v`

## 获取帮助

如果遇到问题：

1. 查看日志文件：`logs/rag_search.log`
2. 运行测试：`pytest tests/ -v`
3. 提交Issue到GitHub仓库

祝使用愉快！
