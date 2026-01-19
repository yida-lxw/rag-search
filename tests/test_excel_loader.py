"""
测试Excel数据加载模块
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader.excel_loader import ExcelLoader, load_excel_data


class TestExcelLoader:
    """测试ExcelLoader类"""

    def test_load_excel_file(self):
        """测试加载Excel文件"""
        # 使用项目中的test.xlsx文件
        excel_file = Path(__file__).parent.parent / "test.xlsx"

        if not excel_file.exists():
            pytest.skip("test.xlsx文件不存在")

        loader = ExcelLoader(str(excel_file))
        records = loader.load()

        # 验证返回结果
        assert isinstance(records, list)
        assert len(records) > 0

        # 验证记录结构
        first_record = records[0]
        assert 'GID' in first_record
        assert 'stdNumber' in first_record
        assert 'CnName' in first_record
        assert 'Range' in first_record

        # 验证GID不为空
        assert first_record['GID'] != ''

    def test_file_not_found(self):
        """测试文件不存在的情况"""
        with pytest.raises(FileNotFoundError):
            ExcelLoader("nonexistent_file.xlsx")

    def test_clean_value(self):
        """测试值清洗功能"""
        # 测试NaN值
        assert ExcelLoader._clean_value(pd.NA) == ""
        assert ExcelLoader._clean_value(None) == ""

        # 测试字符串清洗
        assert ExcelLoader._clean_value("  test  ") == "test"
        assert ExcelLoader._clean_value("test   value") == "test value"

    def test_convenience_function(self):
        """测试便捷函数"""
        excel_file = Path(__file__).parent.parent / "test.xlsx"

        if not excel_file.exists():
            pytest.skip("test.xlsx文件不存在")

        records = load_excel_data(str(excel_file))

        assert isinstance(records, list)
        assert len(records) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
