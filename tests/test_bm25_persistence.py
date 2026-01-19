"""
测试BM25索引持久化功能
"""
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.retriever.hybrid_retriever import HybridRetriever
from unittest.mock import MagicMock


class TestBM25Persistence:
    """测试BM25索引持久化"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        # 清理临时目录
        if temp_path.exists():
            shutil.rmtree(temp_path)

    @pytest.fixture
    def mock_vector_store(self):
        """创建模拟的向量存储"""
        mock = MagicMock()
        mock.search.return_value = []
        return mock

    @pytest.fixture
    def sample_documents(self):
        """创建示例文档"""
        return [
            {
                'id': 'doc1',
                'text': '这是第一个测试文档，包含检验和标准相关内容',
                'metadata': {'GID': 'GID001', 'CnName': '测试标准1'}
            },
            {
                'id': 'doc2',
                'text': '这是第二个测试文档，包含试验和方法相关内容',
                'metadata': {'GID': 'GID002', 'CnName': '测试标准2'}
            },
            {
                'id': 'doc3',
                'text': '这是第三个测试文档，包含质量和控制相关内容',
                'metadata': {'GID': 'GID003', 'CnName': '测试标准3'}
            }
        ]

    @pytest.fixture
    def retriever(self, mock_vector_store, temp_dir):
        """创建检索器实例"""
        return HybridRetriever(
            vector_store=mock_vector_store,
            persist_directory=str(temp_dir),
            use_reranker=False
        )

    def test_build_and_save_bm25_index(self, retriever, sample_documents, temp_dir):
        """测试构建并保存BM25索引"""
        # 构建索引（会自动保存）
        retriever.build_bm25_index(sample_documents)

        # 验证索引已构建
        assert retriever.bm25_index is not None
        assert len(retriever.documents) == 3
        assert len(retriever.doc_ids) == 3

        # 验证文件已保存
        index_path = temp_dir / "bm25_index.pkl"
        docs_path = temp_dir / "documents.pkl"
        assert index_path.exists()
        assert docs_path.exists()

    def test_load_bm25_index(self, retriever, sample_documents, temp_dir):
        """测试加载BM25索引"""
        # 先构建并保存索引
        retriever.build_bm25_index(sample_documents)

        # 创建新的检索器实例
        new_retriever = HybridRetriever(
            vector_store=retriever.vector_store,
            persist_directory=str(temp_dir),
            use_reranker=False
        )

        # 加载索引
        success = new_retriever.load_bm25_index()

        # 验证加载成功
        assert success is True
        assert new_retriever.bm25_index is not None
        assert len(new_retriever.documents) == 3
        assert len(new_retriever.doc_ids) == 3

        # 验证文档内容一致
        for i, doc in enumerate(sample_documents):
            assert new_retriever.documents[i]['id'] == doc['id']
            assert new_retriever.documents[i]['text'] == doc['text']

    def test_load_nonexistent_index(self, retriever):
        """测试加载不存在的索引"""
        # 尝试加载不存在的索引
        success = retriever.load_bm25_index()

        # 验证加载失败
        assert success is False
        assert retriever.bm25_index is None

    def test_bm25_search_after_load(self, retriever, sample_documents, temp_dir):
        """测试加载索引后的BM25搜索"""
        # 构建并保存索引
        retriever.build_bm25_index(sample_documents)

        # 创建新的检索器并加载索引
        new_retriever = HybridRetriever(
            vector_store=retriever.vector_store,
            persist_directory=str(temp_dir),
            use_reranker=False
        )
        new_retriever.load_bm25_index()

        # 执行搜索
        results = new_retriever.bm25_search("检验标准", top_k=2)

        # 验证搜索结果
        assert len(results) > 0
        assert all('id' in r for r in results)
        assert all('score' in r for r in results)
        assert all('source' in r for r in results)
        assert all(r['source'] == 'bm25' for r in results)

    def test_fusion_search_with_persistence(self, retriever, sample_documents, temp_dir):
        """测试融合检索与持久化"""
        # 构建索引
        retriever.build_bm25_index(sample_documents)

        # 模拟向量检索结果
        retriever.vector_store.search.return_value = [
            {
                'id': 'doc1',
                'document': sample_documents[0]['text'],
                'metadata': sample_documents[0]['metadata'],
                'score': 0.9
            }
        ]

        # 执行融合检索
        results = retriever.fusion_search("检验标准", top_k=2)

        # 验证融合结果
        assert len(results) > 0
        assert all('fused_score' in r for r in results)
        assert all('vector_score' in r for r in results)
        assert all('bm25_score' in r for r in results)

    def test_save_without_index(self, retriever):
        """测试在未构建索引时保存"""
        # 尝试保存未构建的索引（应该不会报错，只是警告）
        retriever.save_bm25_index()

        # 验证没有创建文件
        index_path = retriever.persist_directory / "bm25_index.pkl"
        assert not index_path.exists()

    def test_index_persistence_across_sessions(self, mock_vector_store, sample_documents, temp_dir):
        """测试跨会话的索引持久化"""
        # 第一个会话：构建并保存索引
        retriever1 = HybridRetriever(
            vector_store=mock_vector_store,
            persist_directory=str(temp_dir),
            use_reranker=False
        )
        retriever1.build_bm25_index(sample_documents)
        original_search_results = retriever1.bm25_search("检验", top_k=3)

        # 第二个会话：加载索引并搜索
        retriever2 = HybridRetriever(
            vector_store=mock_vector_store,
            persist_directory=str(temp_dir),
            use_reranker=False
        )
        retriever2.load_bm25_index()
        loaded_search_results = retriever2.bm25_search("检验", top_k=3)

        # 验证搜索结果一致
        assert len(original_search_results) == len(loaded_search_results)
        for orig, loaded in zip(original_search_results, loaded_search_results):
            assert orig['id'] == loaded['id']
            assert abs(orig['score'] - loaded['score']) < 1e-6  # 浮点数比较


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
