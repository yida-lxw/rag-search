# RAG-Search

基于RAG（Retrieval-Augmented Generation）实现的Excel文档语义检索系统。

## 项目简介

本项目实现了一个高精度的标准文档检索系统，能够从Excel文件中检索符合用户查询条件的标准文档。系统采用多种RAG优化策略，优先保证搜索准确率。

## 核心特性

### RAG优化策略

1. **Contextual Chunk Headers（块标题增强）**
    - 为Range字段添加元数据标题（标准编号、名称等）
    - 提供更丰富的上下文信息

2. **Query Transformation（查询转换）**
    - 查询清洗和关键词提取
    - 同义词扩展
    - 实体识别

3. **Fusion Retrieval（融合检索）**
    - 向量检索（语义相似度）
    - BM25关键词检索
    - 加权融合两种检索结果

4. **Re-ranker（重排序）**
    - 使用交叉编码器对初步检索结果重排序
    - 显著提高Top-K结果的准确性

### 技术栈

- **向量数据库**: ChromaDB
- **Embedding模型**: BAAI/bge-large-zh-v1.5（中文语义理解）
- **Reranker模型**: BAAI/bge-reranker-large
- **LLM**: 支持OpenAI API兼容接口
- **关键词检索**: BM25算法

## 项目结构

```
rag-search/
├── src/
│   ├── data_loader/          # 数据加载模块
│   │   ├── excel_loader.py   # Excel文件解析
│   │   └── document_processor.py  # 文档增强处理
│   ├── vectorizer/           # 向量化模块
│   │   └── vector_store.py   # 向量存储管理
│   ├── retriever/            # 检索模块
│   │   ├── query_processor.py     # 查询处理
│   │   └── hybrid_retriever.py    # 混合检索器
│   ├── llm_interface/        # LLM接口
│   │   └── llm_client.py     # LLM客户端
│   └── utils/                # 工具模块
│       └── config.py         # 配置管理
├── tests/                    # 单元测试
├── config/                   # 配置文件
│   └── config.yaml
├── data/                     # 数据目录
├── main.py                   # 主程序入口
└── requirements.txt          # 依赖列表
```

## 安装

### 1. 创建虚拟环境

```bash
conda create -n rag-search python=3.10 -y
conda activate rag-search
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

编辑 `config/config.yaml` 文件，设置LLM API密钥：

```yaml
llm:
  api_key: "your-api-key-here"
  base_url: "https://api.openai.com/v1"
  model: "gpt-3.5-turbo"
```

## 使用方法

### 1. 构建索引

首先需要从Excel文件构建向量索引：

```bash
python main.py build --excel ./data/test.xlsx
```

这个过程包括：

- 加载Excel数据
- 文档增强处理
- 向量化
- 构建BM25索引

### 2. 执行检索

构建索引后，可以执行查询：

```bash
python main.py search --query "检验项目范围包含双截断和排放密封试验的标准是哪个？"
```

**不使用LLM（仅返回检索结果）：**

```bash
python main.py search --query "你的查询" --no-llm
```

### 3. 使用自定义配置

```bash
python main.py build --config ./config/custom_config.yaml --excel ./data/your_file.xlsx
```

## Excel文件格式

Excel文件应包含以下字段：

| 字段            | 说明      | 必需 |
|---------------|---------|----|
| GID           | 全局唯一标识符 | ✓  |
| stdNumber     | 标准编号    | ✓  |
| CnName        | 标准中文名称  | ✓  |
| CCS           | 中国标准分类号 | -  |
| ICS           | 国际标准分类号 | -  |
| IssueDate     | 发布日期    | -  |
| ImplementDate | 实施日期    | -  |
| Range         | 标准范围和内容 | ✓  |

## 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_excel_loader.py -v

# 生成覆盖率报告
pytest tests/ --cov=src --cov-report=html
```

## 配置说明

### 向量化配置

```yaml
embedding:
  model_name: "BAAI/bge-large-zh-v1.5"
  batch_size: 32
```

### 检索配置

```yaml
retrieval:
  top_k: 10              # 最终返回结果数
  candidate_k: 30        # 候选结果数
  use_fusion: true       # 是否使用融合检索
  vector_weight: 0.6     # 向量检索权重
  bm25_weight: 0.4       # BM25检索权重
```

### 重排序配置

```yaml
reranker:
  model_name: "BAAI/bge-reranker-large"
  use_reranker: true
  use_fp16: true
```

## 性能优化建议

1. **首次运行**：首次加载模型会下载模型文件，需要一定时间
2. **批处理大小**：根据GPU内存调整 `batch_size`
3. **候选结果数**：增加 `candidate_k` 可以提高召回率，但会增加计算时间
4. **重排序**：重排序能显著提高准确率，但会增加延迟

## 示例查询

```python
# 示例1：查询包含特定试验的标准
"检验项目范围包含双截断和排放密封试验的标准是哪个？"

# 示例2：查询特定领域的标准
"石油化工行业阀门检验相关的标准有哪些？"

# 示例3：查询特定要求的标准
"适用于金属密封副的闸阀标准"
```

## 注意事项

1. **准确率优先**：系统设计优先保证准确率，可能会牺牲部分召回率
2. **LLM依赖**：使用LLM生成答案需要配置API密钥
3. **模型下载**：首次运行会自动下载所需模型（约2-3GB）
4. **内存需求**：建议至少8GB RAM，使用GPU可以加速

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！
