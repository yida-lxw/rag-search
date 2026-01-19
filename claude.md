# rag-search

基于RAG实现对excel文档的语义检索

# 实现思路

+ 解析Excel文件的每一行内容，包装成结构化的JSON数据
+ 对解析后的JSON数据进行向量化，向量数据库可以选择Chroma、FAISS、Milvus任意一种
+ 通过计算用户输入问题的向量与向量数据库中数据的向量相似度来返回数据
+ 将从向量数据库中检索到的数据当做上下文提交给LLM，LLM根据上下文内容，给出最终的结果。

# 项目要求

+ 首先要保证搜索的准确率，次之才是召回率
+ 务必对核心函数进行单元测试
+ 可以考虑从如下几种RAG优化策略中挑选最能达到项目目标的几种策略来提升搜索准确率
    + Simple RAG（基础检索）

    2. Semantic Chunking（语义切分）
    3. Small-to-Big Retrieval（小块查大块答）
    4. Context Enriched Retrieval（上下文增强）
    5. Contextual Chunk Headers（块标题增强）
    6. Document Augmentation（文档增强）
    7. Query Transformation（查询转换）
    8. Re-ranker（重排序）
    9. RSE（相关片段提取）
    10. Contextual Compression（上下文压缩）
    11. Feedback Loop（反馈循环）
    12. Self-RAG（自我检索）
    13. Knowledge Graph（知识图谱）
    14. Hierarchical Indices（层次化索引）
    15. HyDE（假设性文档嵌入）
    16. Fusion（融合检索）
    17. CRAG（纠错RAG）

# Excel文件格式

stdNumber

CnName

CCS

ICS

IssueDate

ImplementDate

Range

GID (全局唯一)