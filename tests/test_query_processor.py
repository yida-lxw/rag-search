"""
测试查询处理模块
"""
import sys
from pathlib import Path

import pytest

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.retriever.query_processor import QueryProcessor, process_user_query


class TestQueryProcessor:
    """测试QueryProcessor类"""

    @pytest.fixture
    def processor(self):
        """创建查询处理器实例"""
        return QueryProcessor()

    def test_clean_query(self, processor):
        """测试查询清洗"""
        # 测试去除多余空格
        assert processor._clean_query("测试  查询") == "测试 查询"

        # 测试去除特殊字符
        cleaned = processor._clean_query("测试！@#查询？")
        assert "！" not in cleaned
        assert "？" not in cleaned

    def test_extract_keywords(self, processor):
        """测试关键词提取"""
        query = "检验项目范围包含双截断和排放密封试验的标准是哪个"
        keywords = processor._extract_keywords(query)

        # 验证返回列表
        assert isinstance(keywords, list)
        assert len(keywords) > 0

        # 验证关键词不包含停用词
        for keyword in keywords:
            assert keyword not in processor.stopwords

    def test_expand_keywords(self, processor):
        """测试关键词扩展"""
        keywords = ['检验', '标准']
        expanded = processor._expand_keywords(keywords)

        # 验证扩展后包含原始关键词
        assert '检验' in expanded
        assert '标准' in expanded

        # 验证包含同义词
        assert len(expanded) >= len(keywords)

    def test_process_query(self, processor):
        """测试完整查询处理"""
        query = "检验项目范围包含双截断和排放密封试验的标准是哪个？"
        result = processor.process_query(query)

        # 验证返回结构
        assert 'original_query' in result
        assert 'cleaned_query' in result
        assert 'keywords' in result
        assert 'expanded_keywords' in result
        assert 'optimized_query' in result

        # 验证原始查询
        assert result['original_query'] == query

        # 验证关键词列表
        assert isinstance(result['keywords'], list)
        assert isinstance(result['expanded_keywords'], list)

    def test_extract_entities(self, processor):
        """测试实体提取"""
        query = "检验项目范围包含双截断和排放密封试验的标准"
        entities = processor.extract_entities(query)

        # 验证返回结构
        assert 'test_types' in entities
        assert 'standards' in entities
        assert 'keywords' in entities

        # 验证试验类型提取
        assert isinstance(entities['test_types'], list)

    def test_convenience_function(self):
        """测试便捷函数"""
        query = "测试查询"
        result = process_user_query(query)

        assert 'original_query' in result
        assert result['original_query'] == query


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
