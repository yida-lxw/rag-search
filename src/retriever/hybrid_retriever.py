"""
检索模块
实现Fusion Retrieval（融合检索）和Re-ranker（重排序）策略
"""
import pickle
from pathlib import Path
from typing import List, Dict

import jieba
from FlagEmbedding import FlagReranker
from loguru import logger
from rank_bm25 import BM25Okapi

from src.utils.time_helper import Timer


class HybridRetriever:
    """混合检索器：结合向量检索和BM25关键词检索"""

    def __init__(
            self,
            vector_store,
            persist_directory: str = "./data/bm25_index",
            reranker_model: str = "BAAI/bge-reranker-large",
            use_reranker: bool = True,
            max_candidate_results: int = 1000,
            rerank_top_n: int = 200
    ):
        """
        初始化混合检索器

        Args:
            vector_store: 向量存储实例
            persist_directory: BM25索引持久化目录
            reranker_model: 重排序模型名称
            use_reranker: 是否使用重排序
            max_candidate_results: 最大候选结果数（用于分页）
            rerank_top_n: 重排序的最大结果数（只对前N条进行重排序以提升性能）
        """
        self.vector_store = vector_store
        self.persist_directory = Path(persist_directory)
        self.use_reranker = use_reranker
        self.max_candidate_results = max_candidate_results
        self.rerank_top_n = rerank_top_n

        # 初始化BM25索引
        self.bm25_index = None
        self.documents = []
        self.doc_ids = []

        # 初始化重排序模型
        if use_reranker:
            logger.info(f"加载重排序模型: {reranker_model}")
            try:
                with Timer("加载重排序模型"):
                    self.reranker = FlagReranker(reranker_model, use_fp16=True)
            except Exception as e:
                logger.warning(f"重排序模型加载失败，将不使用重排序: {e}")
                self.use_reranker = False
                self.reranker = None
        else:
            self.reranker = None

        logger.info("混合检索器初始化完成")

    def build_bm25_index(self, documents: List[dict[str, any]]) -> None:
        """
        构建BM25索引

        Args:
            documents: 文档列表
        """
        logger.info(f"构建BM25索引，文档数: {len(documents)}")

        self.documents = documents
        self.doc_ids = [doc['id'] for doc in documents]

        # 分词
        tokenized_docs = []
        for doc in documents:
            text = doc['text']
            tokens = list(jieba.cut(text))
            tokenized_docs.append(tokens)

        # 构建BM25索引
        self.bm25_index = BM25Okapi(tokenized_docs)

        # 保存索引到磁盘
        self.save_bm25_index()

        logger.info("BM25索引构建完成")

    def save_bm25_index(self) -> None:
        """
        保存BM25索引到磁盘
        """
        if self.bm25_index is None:
            logger.warning("BM25索引未构建，无法保存")
            return

        try:
            # 创建持久化目录
            self.persist_directory.mkdir(parents=True, exist_ok=True)

            # 保存BM25索引
            index_path = self.persist_directory / "bm25_index.pkl"
            with open(index_path, 'wb') as f:
                pickle.dump(self.bm25_index, f)

            # 保存文档和ID
            docs_path = self.persist_directory / "documents.pkl"
            with open(docs_path, 'wb') as f:
                pickle.dump({
                    'documents': self.documents,
                    'doc_ids': self.doc_ids
                }, f)

            logger.info(f"BM25索引已保存到: {self.persist_directory}")

        except Exception as e:
            logger.error(f"保存BM25索引失败: {e}")

    def load_bm25_index(self) -> bool:
        """
        从磁盘加载BM25索引

        Returns:
            bool: 是否加载成功
        """
        try:
            index_path = self.persist_directory / "bm25_index.pkl"
            docs_path = self.persist_directory / "documents.pkl"

            if not index_path.exists() or not docs_path.exists():
                logger.warning(f"BM25索引文件不存在: {self.persist_directory}")
                return False

            # 加载BM25索引
            with open(index_path, 'rb') as f:
                self.bm25_index = pickle.load(f)

            # 加载文档和ID
            with open(docs_path, 'rb') as f:
                data = pickle.load(f)
                self.documents = data['documents']
                self.doc_ids = data['doc_ids']

            logger.info(f"BM25索引已从磁盘加载: {self.persist_directory}")
            logger.info(f"加载了 {len(self.documents)} 个文档")
            return True

        except Exception as e:
            logger.error(f"加载BM25索引失败: {e}")
            return False

    def bm25_search(self, query: str, top_k: int = 20) -> List[dict[str, any]]:
        """
        BM25关键词检索

        Args:
            query: 查询文本
            top_k: 返回top-k结果

        Returns:
            List[Dict]: 检索结果
        """
        if self.bm25_index is None:
            logger.warning("BM25索引未构建")
            return []

        # 分词
        query_tokens = list(jieba.cut(query))

        # 计算BM25分数
        scores = self.bm25_index.get_scores(query_tokens)

        # 获取top-k结果
        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )[:top_k]

        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # 只返回有相关性的结果
                results.append({
                    'id': self.doc_ids[idx],
                    'document': self.documents[idx]['text'],
                    'metadata': self.documents[idx]['metadata'],
                    'score': float(scores[idx]),
                    'source': 'bm25'
                })

        return results

    def vector_search(
            self,
            query: str,
            top_k: int = 20
    ) -> List[dict[str, any]]:
        """
        向量检索

        Args:
            query: 查询文本
            top_k: 返回top-k结果

        Returns:
            List[Dict]: 检索结果
        """
        results = self.vector_store.search(query, top_k=top_k)

        # 添加来源标记
        for result in results:
            result['source'] = 'vector'

        return results

    def fusion_search(
            self,
            query: str,
            top_k: int = 10,
            vector_weight: float = 0.6,
            bm25_weight: float = 0.4
    ) -> List[dict[str, any]]:
        """
        融合检索：结合向量检索和BM25检索

        Args:
            query: 查询文本
            top_k: 最终返回top-k结果
            vector_weight: 向量检索权重
            bm25_weight: BM25检索权重

        Returns:
            List[Dict]: 融合后的检索结果
        """
        # 获取更多候选结果用于融合
        candidate_k = top_k * 3

        # 向量检索
        vector_results = self.vector_search(query, top_k=candidate_k)

        # BM25检索
        bm25_results = self.bm25_search(query, top_k=candidate_k)

        # 融合结果
        fused_results = self._fuse_results(
            vector_results,
            bm25_results,
            vector_weight,
            bm25_weight
        )

        # 取top-k
        fused_results = fused_results[:top_k * 2]  # 为重排序保留更多候选

        return fused_results

    def _fuse_results(
            self,
            vector_results: List[dict[str, any]],
            bm25_results: List[dict[str, any]],
            vector_weight: float,
            bm25_weight: float
    ) -> List[dict[str, any]]:
        """
        融合两种检索结果

        Args:
            vector_results: 向量检索结果
            bm25_results: BM25检索结果
            vector_weight: 向量权重
            bm25_weight: BM25权重

        Returns:
            List[Dict]: 融合后的结果
        """
        # 归一化分数
        vector_results = self._normalize_scores(vector_results)
        bm25_results = self._normalize_scores(bm25_results)

        # 合并结果
        score_dict = {}

        for result in vector_results:
            doc_id = result['id']
            score_dict[doc_id] = {
                'result': result,
                'vector_score': result['score'] * vector_weight,
                'bm25_score': 0
            }

        for result in bm25_results:
            doc_id = result['id']
            if doc_id in score_dict:
                score_dict[doc_id]['bm25_score'] = result['score'] * bm25_weight
            else:
                score_dict[doc_id] = {
                    'result': result,
                    'vector_score': 0,
                    'bm25_score': result['score'] * bm25_weight
                }

        # 计算融合分数
        fused_results = []
        for doc_id, scores in score_dict.items():
            fused_score = scores['vector_score'] + scores['bm25_score']
            result = scores['result'].copy()
            result['fused_score'] = fused_score
            result['vector_score'] = scores['vector_score']
            result['bm25_score'] = scores['bm25_score']
            result['source'] = 'fusion'
            fused_results.append(result)

        # 按融合分数排序
        fused_results.sort(key=lambda x: x['fused_score'], reverse=True)

        return fused_results

    def _normalize_scores(
            self,
            results: List[dict[str, any]]
    ) -> List[dict[str, any]]:
        """
        归一化分数到[0, 1]区间

        Args:
            results: 检索结果

        Returns:
            List[Dict]: 归一化后的结果
        """
        if not results:
            return results

        scores = [r['score'] for r in results if r.get('score') is not None]

        if not scores:
            return results

        min_score = min(scores)
        max_score = max(scores)

        if max_score == min_score:
            for result in results:
                result['score'] = 1.0
        else:
            for result in results:
                if result.get('score') is not None:
                    result['score'] = (result['score'] - min_score) / (max_score - min_score)

        return results

    def rerank(
            self,
            query: str,
            results: List[dict[str, any]],
            top_k: int = 10
    ) -> List[dict[str, any]]:
        """
        重排序

        Args:
            query: 查询文本
            results: 初步检索结果
            top_k: 最终返回top-k结果

        Returns:
            List[Dict]: 重排序后的结果
        """
        if not self.use_reranker or not results:
            return results[:top_k]

        try:
            # 准备文档对
            pairs = [[query, result['document']] for result in results]

            # 计算重排序分数
            rerank_scores = self.reranker.compute_score(pairs, batch_size=32, max_length=512)

            # 如果返回的是单个分数，转换为列表
            if not isinstance(rerank_scores, list):
                rerank_scores = [rerank_scores]

            # 添加重排序分数
            for i, result in enumerate(results):
                result['rerank_score'] = float(rerank_scores[i])

            # 按重排序分数排序
            results.sort(key=lambda x: x['rerank_score'], reverse=True)

            logger.info(f"重排序完成，返回top-{top_k}结果")

        except Exception as e:
            logger.error(f"重排序失败: {e}")

        return results[:top_k]

    def search(
            self,
            query: str,
            top_k: int = 10,
            use_fusion: bool = True,
            page: int = 1,
            page_size: int = 20
    ) -> dict[str, any]:
        """
        执行检索（主入口）

        Args:
            query: 查询文本
            top_k: 检索候选结果数量（用于重排序前）
            use_fusion: 是否使用融合检索
            page: 当前页码（从1开始）
            page_size: 每页返回条数

        Returns:
            Dict: 包含分页信息的检索结果
                - results: 当前页的结果列表
                - total: 总结果数
                - page: 当前页码
                - page_size: 每页条数
                - total_pages: 总页数
        """
        logger.info(f"开始检索，查询: {query}, 页码: {page}, 每页: {page_size}")

        # 参数验证
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 20

        # 计算需要检索的总数量（确保有足够的候选结果）
        # 为了避免遗漏数据，需要检索足够多的候选结果
        # 策略：使用配置的最大候选结果数，同时考虑当前页的需求
        min_required = page * page_size
        # 候选结果数 = min(配置的最大值, max(当前页需求的3倍, 默认最小值500))
        default_min_candidates = 500
        candidate_k = min(
            self.max_candidate_results,
            max(top_k * 3, min_required * 3, default_min_candidates)
        )

        logger.debug(f"候选结果数: {candidate_k} (最大限制: {self.max_candidate_results})")

        # 融合检索或单一检索
        with Timer("执行检索"):
            if use_fusion and self.bm25_index is not None:
                all_results = self.fusion_search(query, top_k=candidate_k)
            else:
                all_results = self.vector_search(query, top_k=candidate_k * 2)

        # 重排序优化：只对前 rerank_top_n 条进行重排序
        if self.use_reranker:
            # 确保重排序范围至少覆盖当前页
            min_rerank_needed = (page - 1) * page_size + page_size
            rerank_limit = max(self.rerank_top_n, min_rerank_needed)

            # 只对前 rerank_limit 条进行重排序
            results_to_rerank = all_results[:rerank_limit]

            if results_to_rerank:
                logger.info(f"重排序前 {len(results_to_rerank)} 条结果（共 {len(all_results)} 条）")
                with Timer("重排序"):
                    reranked_results = self.rerank(query, results_to_rerank, top_k=len(results_to_rerank))

                # 合并重排序结果和未重排序的结果
                remaining_results = all_results[rerank_limit:]
                all_results = reranked_results + remaining_results
            else:
                all_results = all_results[:candidate_k]
        else:
            all_results = all_results[:candidate_k]

        # 计算分页信息
        total = len(all_results)
        total_pages = (total + page_size - 1) // page_size  # 向上取整

        # 计算当前页的起始和结束索引
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size

        # 获取当前页的结果
        page_results = all_results[start_idx:end_idx]

        logger.info(f"检索完成，总结果数: {total}, 当前页: {page}/{total_pages}, 返回 {len(page_results)} 个结果")

        return {
            'results': page_results,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': total_pages
        }
