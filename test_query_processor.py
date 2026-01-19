"""
测试查询处理器的关键词提取功能（含领域相关性过滤）
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.retriever.query_processor import QueryProcessor


def test_keyword_extraction():
    """测试关键词提取（启用领域过滤）"""
    processor = QueryProcessor(use_domain_filter=True, similarity_threshold=0.6)

    # 测试用例
    test_queries = [
        "跟压敏胶粘制品有关的标准有哪些？",
        "检验项目范围包含双截断和排放密封试验的标准是哪个？",
        "石油化工行业阀门检验相关标准",
        "适用于金属密封副的闸阀标准有哪些",
        "什么标准涉及压力容器的检测要求？",
        "关于互联网软件开发的标准",  # 测试非标准领域
    ]

    print("=" * 80)
    print("关键词提取测试（启用领域相关性过滤）")
    print(f"相似度阈值: {processor.similarity_threshold}")
    print("=" * 80)

    for query in test_queries:
        print(f"\n原始查询: {query}")
        result = processor.process_query(query)

        print(f"清洗后查询: {result['cleaned_query']}")
        print(f"提取的关键词: {result['keywords']}")
        print(f"关键词数量: {len(result['keywords'])}")
        print("-" * 80)


def test_without_domain_filter():
    """测试关键词提取（不启用领域过滤）"""
    processor = QueryProcessor(use_domain_filter=False)

    query = "跟压敏胶粘制品有关的标准有哪些？"

    print("\n" + "=" * 80)
    print("关键词提取测试（不启用领域过滤）")
    print("=" * 80)

    print(f"\n原始查询: {query}")
    result = processor.process_query(query)

    print(f"提取的关键词: {result['keywords']}")
    print(f"关键词数量: {len(result['keywords'])}")
    print("-" * 80)


def test_similarity_threshold():
    """测试不同相似度阈值的效果"""
    query = "跟压敏胶粘制品有关的标准有哪些？"

    thresholds = [0.4, 0.6, 0.8]

    print("\n" + "=" * 80)
    print("不同相似度阈值测试")
    print("=" * 80)

    for threshold in thresholds:
        processor = QueryProcessor(use_domain_filter=True, similarity_threshold=threshold)
        result = processor.process_query(query)

        print(f"\n阈值 {threshold}: {result['keywords']}")


if __name__ == '__main__':
    test_keyword_extraction()
    test_without_domain_filter()
    test_similarity_threshold()
