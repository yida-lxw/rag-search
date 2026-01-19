"""
配置加载工具
"""
from pathlib import Path
from typing import Any

import yaml
from loguru import logger


class Config:
    """配置管理类"""

    def __init__(self, config_path: str = "./config/config.yaml"):
        """
        初始化配置

        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> dict[str, any]:
        """加载配置文件"""
        if not self.config_path.exists():
            logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
            return self._get_default_config()

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"成功加载配置文件: {self.config_path}")
            return config
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}，使用默认配置")
            return self._get_default_config()

    def _get_default_config(self) -> dict[str, any]:
        """获取默认配置"""
        return {
            'embedding': {
                'model_name': 'BAAI/bge-large-zh-v1.5',
                'batch_size': 32
            },
            'reranker': {
                'model_name': 'BAAI/bge-reranker-large',
                'use_reranker': True,
                'use_fp16': True
            },
            'vector_store': {
                'collection_name': 'standards',
                'persist_directory': './data/chroma_db'
            },
            'bm25': {
                'persist_directory': './data/bm25_index'
            },
            'retrieval': {
                'top_k': 10,
                'candidate_k': 30,
                'use_fusion': True,
                'vector_weight': 0.6,
                'bm25_weight': 0.4,
                'min_score': 0.3
            },
            'llm': {
                'api_key': '',
                'base_url': 'https://api.openai.com/v1',
                'model': 'gpt-3.5-turbo',
                'temperature': 0.1,
                'max_tokens': 1000
            },
            'data': {
                'excel_file': './data/test.xlsx',
                'output_dir': './output'
            },
            'logging': {
                'level': 'INFO',
                'format': '<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>',
                'file': './logs/rag_search.log'
            }
        }

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项

        Args:
            key: 配置键，支持点号分隔的多级键，如 'llm.api_key'
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> None:
        """
        设置配置项

        Args:
            key: 配置键
            value: 配置值
        """
        keys = key.split('.')
        config = self.config

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def save(self, output_path: str = None) -> None:
        """
        保存配置到文件

        Args:
            output_path: 输出路径，默认为原配置文件路径
        """
        if output_path is None:
            output_path = self.config_path

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, allow_unicode=True, default_flow_style=False)
            logger.info(f"配置已保存到: {output_path}")
        except Exception as e:
            logger.error(f"保存配置失败: {e}")


# 全局配置实例
_config_instance = None


def get_config(config_path: str = "./config/config.yaml") -> Config:
    """
    获取全局配置实例

    Args:
        config_path: 配置文件路径

    Returns:
        Config: 配置实例
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config(config_path)
    return _config_instance
