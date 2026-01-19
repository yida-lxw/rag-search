"""
文档增强与处理模块
实现Contextual Chunk Headers策略，为Range字段添加元数据标题
"""
from typing import List, Dict

from loguru import logger


class DocumentProcessor:
    """文档处理器，负责增强文档内容"""

    def __init__(self):
        """初始化文档处理器"""
        logger.info("初始化文档处理器")

    def process_documents(self, records: List[dict[str, any]]) -> List[dict[str, any]]:
        """
        处理文档列表，为每个文档添加增强信息

        Args:
            records: 原始记录列表

        Returns:
            List[Dict]: 增强后的记录列表
        """
        processed_records = []

        for record in records:
            enhanced_record = self._enhance_document(record)
            processed_records.append(enhanced_record)

        logger.info(f"成功处理 {len(processed_records)} 个文档")
        return processed_records

    def _enhance_document(self, record: dict[str, any]) -> dict[str, any]:
        """
        增强单个文档
        策略：Contextual Chunk Headers - 为Range字段添加元数据标题

        Args:
            record: 原始记录

        Returns:
            Dict: 增强后的记录
        """
        # 构建增强的文本内容
        enhanced_text = self._build_enhanced_text(record)

        # 创建增强后的记录
        enhanced_record = record.copy()
        enhanced_record['enhanced_text'] = enhanced_text
        enhanced_record['original_range'] = record.get('Range', '')

        return enhanced_record

    def _build_enhanced_text(self, record: dict[str, any]) -> str:
        """
        构建增强文本
        将元数据信息与Range内容结合，提供更丰富的上下文

        Args:
            record: 记录

        Returns:
            str: 增强后的文本
        """
        parts = []

        # 添加标准编号
        if record.get('stdNumber'):
            parts.append(f"标准编号: {record['stdNumber']}")

        # 添加标准名称
        if record.get('CnName'):
            parts.append(f"标准名称: {record['CnName']}")

        # 添加分类信息
        if record.get('CCS'):
            parts.append(f"中国标准分类号(CCS): {record['CCS']}")

        if record.get('ICS'):
            parts.append(f"国际标准分类号(ICS): {record['ICS']}")

        # 添加日期信息
        if record.get('IssueDate'):
            parts.append(f"发布日期: {record['IssueDate']}")

        if record.get('ImplementDate'):
            parts.append(f"实施日期: {record['ImplementDate']}")

        # 添加Range内容（核心检索字段）
        if record.get('Range'):
            parts.append(f"\n标准范围和内容:\n{record['Range']}")

        # 组合所有部分
        enhanced_text = '\n'.join(parts)

        return enhanced_text

    def create_searchable_document(self, record: dict[str, any]) -> dict[str, any]:
        """
        创建可搜索的文档对象
        用于向量化和存储

        Args:
            record: 增强后的记录

        Returns:
            Dict: 可搜索的文档对象
        """
        return {
            'id': record['GID'],
            'text': record['enhanced_text'],
            'metadata': {
                'stdNumber': record.get('stdNumber', ''),
                'CnName': record.get('CnName', ''),
                'CCS': record.get('CCS', ''),
                'ICS': record.get('ICS', ''),
                'IssueDate': record.get('IssueDate', ''),
                'ImplementDate': record.get('ImplementDate', ''),
                'GID': record['GID'],
                'original_range': record.get('original_range', '')
            }
        }


def process_excel_records(records: List[dict[str, any]]) -> List[dict[str, any]]:
    """
    便捷函数：处理Excel记录

    Args:
        records: 原始记录列表

    Returns:
        List[Dict]: 可搜索的文档列表
    """
    processor = DocumentProcessor()
    enhanced_records = processor.process_documents(records)

    searchable_docs = []
    for record in enhanced_records:
        doc = processor.create_searchable_document(record)
        searchable_docs.append(doc)

    return searchable_docs
