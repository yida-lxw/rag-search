"""
分页功能示例脚本

演示如何使用RAG检索系统的分页功能
"""
from main import RAGSearchSystem


def example_basic_pagination():
    """示例1: 基本分页使用"""
    print("\n" + "=" * 60)
    print("示例1: 基本分页使用")
    print("=" * 60)

    system = RAGSearchSystem(config_path="./config/config.yaml")

    # 搜索第1页，每页5条
    result = system.search(
        query="阀门密封试验",
        use_llm=False,  # 不使用LLM以加快演示速度
        page=1,
        page_size=5
    )

    # 打印分页信息
    pagination = result['pagination']
    print(f"\n分页信息:")
    print(f"  当前页: {pagination['page']}/{pagination['total_pages']}")
    print(f"  每页条数: {pagination['page_size']}")
    print(f"  总结果数: {pagination['total']}")

    # 打印当前页的GID
    print(f"\n当前页的GID:")
    for i, gid in enumerate(result['gids'], 1):
        print(f"  {i}. {gid}")


def example_iterate_pages():
    """示例2: 遍历所有页"""
    print("\n" + "=" * 60)
    print("示例2: 遍历所有页")
    print("=" * 60)

    system = RAGSearchSystem(config_path="./config/config.yaml")

    query = "阀门密封试验"
    page_size = 5
    all_gids = []

    # 获取第一页以了解总页数
    result = system.search(
        query=query,
        use_llm=False,
        page=1,
        page_size=page_size
    )
    total_pages = result['pagination']['total_pages']
    print(f"\n总共有 {total_pages} 页")

    # 遍历前3页（演示用）
    max_pages = min(3, total_pages)
    for page in range(1, max_pages + 1):
        result = system.search(
            query=query,
            use_llm=False,
            page=page,
            page_size=page_size
        )
        all_gids.extend(result['gids'])
        print(f"\n第 {page} 页的GID: {result['gids']}")

    print(f"\n前 {max_pages} 页共找到 {len(all_gids)} 个标准")


def example_different_page_sizes():
    """示例3: 不同的每页条数"""
    print("\n" + "=" * 60)
    print("示例3: 不同的每页条数")
    print("=" * 60)

    system = RAGSearchSystem(config_path="./config/config.yaml")

    query = "阀门密封试验"

    # 测试不同的每页条数
    for page_size in [5, 10, 20]:
        result = system.search(
            query=query,
            use_llm=False,
            page=1,
            page_size=page_size
        )

        pagination = result['pagination']
        print(f"\n每页 {page_size} 条:")
        print(f"  总页数: {pagination['total_pages']}")
        print(f"  当前页结果数: {len(result['gids'])}")


def example_edge_cases():
    """示例4: 边界情况处理"""
    print("\n" + "=" * 60)
    print("示例4: 边界情况处理")
    print("=" * 60)

    system = RAGSearchSystem(config_path="./config/config.yaml")

    query = "阀门密封试验"

    # 测试无效页码（会被修正为1）
    print("\n测试无效页码 (page=0):")
    result = system.search(query=query, use_llm=False, page=0, page_size=5)
    print(f"  实际页码: {result['pagination']['page']}")

    # 测试无效每页条数（会被修正为20）
    print("\n测试无效每页条数 (page_size=0):")
    result = system.search(query=query, use_llm=False, page=1, page_size=0)
    print(f"  实际每页条数: {result['pagination']['page_size']}")

    # 测试超出范围的页码
    print("\n测试超出范围的页码 (page=999):")
    result = system.search(query=query, use_llm=False, page=999, page_size=5)
    print(f"  总页数: {result['pagination']['total_pages']}")
    print(f"  当前页结果数: {len(result['gids'])}")


def example_with_llm():
    """示例5: 使用LLM的分页"""
    print("\n" + "=" * 60)
    print("示例5: 使用LLM的分页")
    print("=" * 60)

    system = RAGSearchSystem(config_path="./config/config.yaml")

    # 搜索第1页，每页3条，使用LLM
    result = system.search(
        query="阀门密封试验",
        use_llm=True,
        page=1,
        page_size=3
    )

    # 打印分页信息
    pagination = result['pagination']
    print(f"\n分页信息:")
    print(f"  当前页: {pagination['page']}/{pagination['total_pages']}")
    print(f"  总结果数: {pagination['total']}")

    # 打印LLM答案
    if result.get('answer'):
        print(f"\nLLM分析结果:")
        print(f"  符合条件的GID数量: {len(result['answer']['gids'])}")
        print(f"  GID列表: {result['answer']['gids']}")


def main():
    """运行所有示例"""
    print("\n" + "=" * 60)
    print("RAG检索系统 - 分页功能示例")
    print("=" * 60)

    try:
        # 运行示例1: 基本分页使用
        example_basic_pagination()

        # 运行示例2: 遍历所有页
        example_iterate_pages()

        # 运行示例3: 不同的每页条数
        example_different_page_sizes()

        # 运行示例4: 边界情况处理
        example_edge_cases()

        # 运行示例5: 使用LLM的分页（可选，需要配置API密钥）
        # example_with_llm()

        print("\n" + "=" * 60)
        print("所有示例运行完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n错误: {e}")
        print("\n提示: 请确保已经构建了索引")
        print("运行: python main.py build --excel <excel文件路径>")


if __name__ == '__main__':
    main()
