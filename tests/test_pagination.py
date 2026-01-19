"""
分页功能单元测试
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.retriever.hybrid_retriever import HybridRetriever


class TestPagination(unittest.TestCase):
    """测试分页功能"""

    def setUp(self):
        """设置测试环境"""
        # 创建模拟的向量存储
        self.mock_vector_store = Mock()

        # 创建检索器实例（不使用重排序以简化测试）
        self.retriever = HybridRetriever(
            vector_store=self.mock_vector_store,
            use_reranker=False
        )

        # 创建模拟的搜索结果（50个结果）
        self.mock_results = []
        for i in range(50):
            self.mock_results.append({
                'id': f'doc_{i}',
                'document': f'这是文档 {i} 的内容',
                'metadata': {'GID': f'GID_{i}'},
                'score': 1.0 - (i * 0.01)  # 分数递减
            })

    def test_pagination_first_page(self):
        """测试第一页"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，获取第1页，每页10条
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=1,
            page_size=10
        )

        # 验证分页信息
        self.assertEqual(result['page'], 1)
        self.assertEqual(result['page_size'], 10)
        self.assertEqual(result['total'], 50)
        self.assertEqual(result['total_pages'], 5)

        # 验证返回的结果数量
        self.assertEqual(len(result['results']), 10)

        # 验证返回的是前10个结果
        self.assertEqual(result['results'][0]['id'], 'doc_0')
        self.assertEqual(result['results'][9]['id'], 'doc_9')

    def test_pagination_middle_page(self):
        """测试中间页"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，获取第3页，每页10条
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=3,
            page_size=10
        )

        # 验证分页信息
        self.assertEqual(result['page'], 3)
        self.assertEqual(result['page_size'], 10)
        self.assertEqual(result['total'], 50)
        self.assertEqual(result['total_pages'], 5)

        # 验证返回的结果数量
        self.assertEqual(len(result['results']), 10)

        # 验证返回的是第21-30个结果
        self.assertEqual(result['results'][0]['id'], 'doc_20')
        self.assertEqual(result['results'][9]['id'], 'doc_29')

    def test_pagination_last_page(self):
        """测试最后一页"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，获取第5页，每页10条
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=5,
            page_size=10
        )

        # 验证分页信息
        self.assertEqual(result['page'], 5)
        self.assertEqual(result['page_size'], 10)
        self.assertEqual(result['total'], 50)
        self.assertEqual(result['total_pages'], 5)

        # 验证返回的结果数量
        self.assertEqual(len(result['results']), 10)

        # 验证返回的是最后10个结果
        self.assertEqual(result['results'][0]['id'], 'doc_40')
        self.assertEqual(result['results'][9]['id'], 'doc_49')

    def test_pagination_partial_last_page(self):
        """测试不完整的最后一页"""
        # 创建45个结果（最后一页只有5个）
        partial_results = self.mock_results[:45]
        self.mock_vector_store.search = Mock(return_value=partial_results.copy())

        # 执行搜索，获取第5页，每页10条
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=5,
            page_size=10
        )

        # 验证分页信息
        self.assertEqual(result['page'], 5)
        self.assertEqual(result['page_size'], 10)
        self.assertEqual(result['total'], 45)
        self.assertEqual(result['total_pages'], 5)

        # 验证返回的结果数量（只有5个）
        self.assertEqual(len(result['results']), 5)

        # 验证返回的是最后5个结果
        self.assertEqual(result['results'][0]['id'], 'doc_40')
        self.assertEqual(result['results'][4]['id'], 'doc_44')

    def test_pagination_beyond_last_page(self):
        """测试超出最后一页"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，获取第10页（超出范围），每页10条
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=10,
            page_size=10
        )

        # 验证分页信息
        self.assertEqual(result['page'], 10)
        self.assertEqual(result['page_size'], 10)
        self.assertEqual(result['total'], 50)
        self.assertEqual(result['total_pages'], 5)

        # 验证返回空结果
        self.assertEqual(len(result['results']), 0)

    def test_pagination_custom_page_size(self):
        """测试自定义每页条数"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，获取第2页，每页15条
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=2,
            page_size=15
        )

        # 验证分页信息
        self.assertEqual(result['page'], 2)
        self.assertEqual(result['page_size'], 15)
        self.assertEqual(result['total'], 50)
        self.assertEqual(result['total_pages'], 4)  # 50 / 15 = 3.33，向上取整为4

        # 验证返回的结果数量
        self.assertEqual(len(result['results']), 15)

        # 验证返回的是第16-30个结果
        self.assertEqual(result['results'][0]['id'], 'doc_15')
        self.assertEqual(result['results'][14]['id'], 'doc_29')

    def test_pagination_default_page_size(self):
        """测试默认每页条数（20条）"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，使用默认每页条数
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=1
        )

        # 验证分页信息
        self.assertEqual(result['page'], 1)
        self.assertEqual(result['page_size'], 20)
        self.assertEqual(result['total'], 50)
        self.assertEqual(result['total_pages'], 3)  # 50 / 20 = 2.5，向上取整为3

        # 验证返回的结果数量
        self.assertEqual(len(result['results']), 20)

    def test_pagination_invalid_page_number(self):
        """测试无效的页码（小于1）"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，页码为0（应该被修正为1）
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=0,
            page_size=10
        )

        # 验证页码被修正为1
        self.assertEqual(result['page'], 1)
        self.assertEqual(len(result['results']), 10)
        self.assertEqual(result['results'][0]['id'], 'doc_0')

    def test_pagination_invalid_page_size(self):
        """测试无效的每页条数（小于1）"""
        # 模拟向量搜索返回所有结果
        self.mock_vector_store.search = Mock(return_value=self.mock_results.copy())

        # 执行搜索，每页条数为0（应该被修正为20）
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=1,
            page_size=0
        )

        # 验证每页条数被修正为20
        self.assertEqual(result['page_size'], 20)
        self.assertEqual(len(result['results']), 20)

    def test_pagination_empty_results(self):
        """测试空结果集"""
        # 模拟向量搜索返回空结果
        self.mock_vector_store.search = Mock(return_value=[])

        # 执行搜索
        result = self.retriever.search(
            query="测试查询",
            top_k=50,
            use_fusion=False,
            page=1,
            page_size=10
        )

        # 验证分页信息
        self.assertEqual(result['page'], 1)
        self.assertEqual(result['page_size'], 10)
        self.assertEqual(result['total'], 0)
        self.assertEqual(result['total_pages'], 0)

        # 验证返回空结果
        self.assertEqual(len(result['results']), 0)


if __name__ == '__main__':
    unittest.main()
