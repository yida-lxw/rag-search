"""
测试文档处理模块
"""
import sys
from pathlib import Path

import pytest

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader.document_processor import DocumentProcessor, process_excel_records


class TestDocumentProcessor:
    """测试DocumentProcessor类"""

    @pytest.fixture
    def sample_record(self):
        """示例记录"""
        return {
            'GID': 'TEST001',
            'stdNumber': 'GB/T 12345-2020',
            'CnName': '测试标准',
            'CCS': 'J74',
            'ICS': '23.060.01',
            'IssueDate': '2020-01-01',
            'ImplementDate': '2020-07-01',
            'Range': '本标准规定了测试的术语和定义、要求、试验方法。'
        }

    def test_enhance_document(self, sample_record):
        """测试文档增强"""
        processor = DocumentProcessor()
        enhanced = processor._enhance_document(sample_record)

        # 验证增强后的记录包含必要字段
        assert 'enhanced_text' in enhanced
        assert 'original_range' in enhanced

        # 验证增强文本包含元数据
        enhanced_text = enhanced['enhanced_text']
        assert 'GB/T 12345-2020' in enhanced_text
        assert '测试标准' in enhanced_text
        assert '本标准规定了测试的术语和定义、要求、试验方法。' in enhanced_text

    def test_create_searchable_document(self, sample_record):
        """测试创建可搜索文档"""
        processor = DocumentProcessor()
        enhanced = processor._enhance_document(sample_record)
        searchable = processor.create_searchable_document(enhanced)

        # 验证可搜索文档结构
        assert 'id' in searchable
        assert 'text' in searchable
        assert 'metadata' in searchable

        # 验证ID
        assert searchable['id'] == 'TEST001'

        # 验证元数据
        metadata = searchable['metadata']
        assert metadata['GID'] == 'TEST001'
        assert metadata['stdNumber'] == 'GB/T 12345-2020'

    def test_process_documents(self, sample_record):
        """测试批量处理文档"""
        processor = DocumentProcessor()
        records = [sample_record] * 3  # 创建3个相同的记录

        processed = processor.process_documents(records)

        assert len(processed) == 3
        for record in processed:
            assert 'enhanced_text' in record
            assert 'original_range' in record

    def test_convenience_function(self, sample_record):
        """测试便捷函数"""
        records = [sample_record]
        searchable_docs = process_excel_records(records)

        assert len(searchable_docs) == 1
        assert searchable_docs[0]['id'] == 'TEST001'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
