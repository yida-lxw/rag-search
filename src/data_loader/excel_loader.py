"""
Excel数据加载模块
负责解析Excel文件并转换为结构化JSON数据
"""
from pathlib import Path
from typing import List, Dict, Any

import pandas as pd
from loguru import logger


class ExcelLoader:
    """Excel文件加载器"""

    def __init__(self, file_path: str):
        """
        初始化Excel加载器

        Args:
            file_path: Excel文件路径
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel文件不存在: {file_path}")

        logger.info(f"初始化Excel加载器: {file_path}")

    def load(self) -> List[dict[str, any]]:
        """
        加载Excel文件并转换为结构化数据

        Returns:
            List[Dict]: 每行数据的字典列表
        """
        try:
            # 读取Excel文件
            df = pd.read_excel(self.file_path, engine='openpyxl')

            # 数据清洗：去除空行
            df = df.dropna(how='all')

            # 验证必需字段
            required_fields = ['stdNumber', 'CnName', 'CCS', 'ICS',
                               'IssueDate', 'ImplementDate', 'Range', 'GID']
            missing_fields = [field for field in required_fields if field not in df.columns]

            if missing_fields:
                logger.warning(f"缺少字段: {missing_fields}")

            # 转换为字典列表
            records = []
            for idx, row in df.iterrows():
                record = self._process_row(row, idx)
                if record:
                    records.append(record)

            logger.info(f"成功加载 {len(records)} 条记录")
            return records

        except Exception as e:
            logger.error(f"加载Excel文件失败: {e}")
            raise

    def _process_row(self, row: pd.Series, idx: int) -> dict[str, any]:
        """
        处理单行数据

        Args:
            row: pandas Series对象
            idx: 行索引

        Returns:
            Dict: 处理后的记录
        """
        try:
            # 提取字段，处理NaN值
            record = {
                'stdNumber': self._clean_value(row.get('stdNumber', '')),
                'CnName': self._clean_value(row.get('CnName', '')),
                'CCS': self._clean_value(row.get('CCS', '')),
                'ICS': self._clean_value(row.get('ICS', '')),
                'IssueDate': self._clean_value(row.get('IssueDate', '')),
                'ImplementDate': self._clean_value(row.get('ImplementDate', '')),
                'Range': self._clean_value(row.get('Range', '')),
                'GID': self._clean_value(row.get('GID', ''))
            }

            # 验证GID是否存在（必需字段）
            if not record['GID']:
                logger.warning(f"第 {idx + 2} 行缺少GID，跳过")
                return None

            # 验证Range字段是否存在（核心检索字段）
            if not record['Range']:
                logger.warning(f"第 {idx + 2} 行缺少Range字段，GID: {record['GID']}")

            return record

        except Exception as e:
            logger.error(f"处理第 {idx + 2} 行数据失败: {e}")
            return None

    @staticmethod
    def _clean_value(value: Any) -> str:
        """
        清洗字段值

        Args:
            value: 原始值

        Returns:
            str: 清洗后的字符串
        """
        if pd.isna(value):
            return ""

        # 转换为字符串并去除首尾空格
        value_str = str(value).strip()

        # 去除多余的空白字符
        value_str = ' '.join(value_str.split())

        return value_str


def load_excel_data(file_path: str) -> List[dict[str, any]]:
    """
    便捷函数：加载Excel数据

    Args:
        file_path: Excel文件路径

    Returns:
        List[Dict]: 记录列表
    """
    loader = ExcelLoader(file_path)
    return loader.load()
