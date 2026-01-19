"""
RAG检索系统使用示例
演示如何使用系统进行索引构建和查询
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from main import RAGSearchSystem


def example_build_index():
    """示例：构建索引"""
    print("=" * 60)
    print("示例1: 构建索引")
    print("=" * 60)

    # 初始化系统
    system = RAGSearchSystem(config_path="./config/config.yaml")

    # 构建索引
    system.build_index(excel_file="data/test.xlsx")

    print("\n索引构建完成！")


def example_search_with_llm():
    """示例：使用LLM进行检索"""
    print("\n" + "=" * 60)
    print("示例2: 使用LLM进行检索")
    print("=" * 60)

    # 初始化系统
    system = RAGSearchSystem(config_path="./config/config.yaml")

    # 执行查询
    query = "检验项目范围包含双截断和排放密封试验的标准是哪个？"
    result = system.search(query=query, use_llm=True)

    # 打印结果
    print(f"\n查询: {result['query']}")
    print(f"找到 {len(result['gids'])} 个符合条件的标准")
    print(f"GIDs: {result['gids']}")

    if 'answer' in result and result['answer']:
        print(f"\nLLM答案:")
        print(result['answer'].get('answer', ''))


def example_search_without_llm():
    """示例：不使用LLM进行检索"""
    print("\n" + "=" * 60)
    print("示例3: 不使用LLM进行检索（仅向量检索）")
    print("=" * 60)

    # 初始化系统
    system = RAGSearchSystem(config_path="./config/config.yaml")

    # 执行查询
    query = "阀门检验标准"
    result = system.search(query=query, use_llm=False)

    # 打印结果
    print(f"\n查询: {result['query']}")
    print(f"找到 {len(result['results'])} 个相关标准\n")

    # 打印前5个结果
    for i, doc in enumerate(result['results'][:5], 1):
        metadata = doc.get('metadata', {})
        print(f"{i}. GID: {metadata.get('GID', 'Unknown')}")
        print(f"   标准编号: {metadata.get('stdNumber', 'Unknown')}")
        print(f"   标准名称: {metadata.get('CnName', 'Unknown')}")
        print(f"   相似度分数: {doc.get('rerank_score', doc.get('score', 0)):.4f}")
        print()


def example_multiple_queries():
    """示例：批量查询"""
    print("\n" + "=" * 60)
    print("示例4: 批量查询")
    print("=" * 60)

    # 初始化系统
    system = RAGSearchSystem(config_path="./config/config.yaml")

    # 多个查询
    queries = [
        "检验项目范围包含双截断和排放密封试验的标准",
        "适用于金属密封副的闸阀标准",
        "石油化工行业阀门检验相关标准"
    ]

    for i, query in enumerate(queries, 1):
        print(f"\n查询 {i}: {query}")
        result = system.search(query=query, use_llm=False)
        print(f"找到 {len(result['results'])} 个相关标准")

        # 打印前3个结果的GID
        top_gids = [r['metadata']['GID'] for r in result['results'][:3]]
        print(f"Top-3 GIDs: {top_gids}")


def main():
    """主函数"""
    print("RAG检索系统使用示例\n")

    # 选择要运行的示例
    print("请选择要运行的示例:")
    print("1. 构建索引")
    print("2. 使用LLM进行检索")
    print("3. 不使用LLM进行检索")
    print("4. 批量查询")
    print("5. 运行所有示例")

    choice = input("\n请输入选项 (1-5): ").strip()

    if choice == '1':
        example_build_index()
    elif choice == '2':
        example_search_with_llm()
    elif choice == '3':
        example_search_without_llm()
    elif choice == '4':
        example_multiple_queries()
    elif choice == '5':
        example_build_index()
        example_search_with_llm()
        example_search_without_llm()
        example_multiple_queries()
    else:
        print("无效的选项！")


if __name__ == '__main__':
    main()
