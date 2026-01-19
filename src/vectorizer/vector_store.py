"""
向量化与存储模块
使用sentence-transformers进行向量化，ChromaDB进行存储
"""
from pathlib import Path
from typing import List, Dict, Optional

import chromadb
from loguru import logger
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

from src.utils.time_helper import Timer


class VectorStore:
    """向量存储管理器"""

    def __init__(
            self,
            collection_name: str = "standards",
            persist_directory: str = "./data/chroma_db",
            model_name: str = "BAAI/bge-large-zh-v1.5"
    ):
        """
        初始化向量存储

        Args:
            collection_name: 集合名称
            persist_directory: 持久化目录
            model_name: 向量化模型名称
        """
        self.collection_name = collection_name
        self.persist_directory = Path(persist_directory)
        self.model_name = model_name

        # 创建持久化目录
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        # 初始化向量化模型
        logger.info(f"加载向量化模型: {model_name}")
        with Timer("加载向量化模型"):
            self.embedding_model = SentenceTransformer(model_name)

        # 初始化ChromaDB客户端
        logger.info(f"初始化ChromaDB，持久化目录: {persist_directory}")
        with Timer("初始化ChromaDB"):
            self.client = chromadb.PersistentClient(
                path=str(self.persist_directory)
            )

            # 获取或创建集合
            self.collection = self._get_or_create_collection()

    def _get_or_create_collection(self):
        """获取或创建集合"""
        try:
            # 尝试获取现有集合
            collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"使用现有集合: {self.collection_name}")
        except Exception:
            # 创建新集合
            collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
            )
            logger.info(f"创建新集合: {self.collection_name}")

        return collection

    def add_documents(
            self,
            documents: List[dict[str, any]],
            batch_size: int = 32
    ) -> None:
        """
        添加文档到向量数据库

        Args:
            documents: 文档列表，每个文档包含id, text, metadata
            batch_size: 批处理大小
        """
        if not documents:
            logger.warning("没有文档需要添加")
            return

        logger.info(f"开始向量化并存储 {len(documents)} 个文档")

        # 批量处理
        for i in tqdm(range(0, len(documents), batch_size), desc="向量化进度"):
            batch = documents[i:i + batch_size]

            # 提取文本和元数据
            ids = [doc['id'] for doc in batch]
            texts = [doc['text'] for doc in batch]
            metadatas = [doc['metadata'] for doc in batch]

            # 向量化
            embeddings = self.embedding_model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=False
            ).tolist()

            # 存储到ChromaDB
            try:
                self.collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metadatas
                )
            except Exception as e:
                logger.error(f"批次 {i // batch_size + 1} 存储失败: {e}")
                raise

        logger.info(f"成功存储 {len(documents)} 个文档")

    def search(
            self,
            query: str,
            top_k: int = 10,
            filter_dict: Optional[dict[str, any]] = None
    ) -> List[Dict[str, any]]:
        """
        向量检索

        Args:
            query: 查询文本
            top_k: 返回top-k结果
            filter_dict: 元数据过滤条件

        Returns:
            List[Dict]: 检索结果列表
        """
        # 向量化查询
        query_embedding = self.embedding_model.encode(
            query,
            normalize_embeddings=True
        ).tolist()

        # 执行检索
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filter_dict
        )

        # 格式化结果
        formatted_results = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    'id': results['ids'][0][i],
                    'document': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else None,
                    'score': 1 - results['distances'][0][i] if 'distances' in results else None
                })

        return formatted_results

    def delete_collection(self) -> None:
        """删除集合"""
        try:
            self.client.delete_collection(name=self.collection_name)
            logger.info(f"已删除集合: {self.collection_name}")
        except Exception as e:
            logger.error(f"删除集合失败: {e}")

    def get_collection_count(self) -> int:
        """获取集合中的文档数量"""
        return self.collection.count()

    def clear_collection(self) -> None:
        """清空集合"""
        try:
            # 删除旧集合
            self.client.delete_collection(name=self.collection_name)
            # 创建新集合
            self.collection = self._get_or_create_collection()
            logger.info(f"已清空集合: {self.collection_name}")
        except Exception as e:
            logger.error(f"清空集合失败: {e}")
            raise
