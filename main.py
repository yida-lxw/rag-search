"""
RAG检索系统主程序
"""
import argparse
import sys
from pathlib import Path

from loguru import logger

from src.data_loader.document_processor import process_excel_records
from src.data_loader.excel_loader import load_excel_data
from src.llm_interface.llm_client import LLMInterface
from src.retriever.hybrid_retriever import HybridRetriever
from src.retriever.query_processor import QueryProcessor
from src.utils.config import get_config
from src.utils.time_helper import get_time, Timer
from src.vectorizer.vector_store import VectorStore


class RAGSearchSystem:
    """RAG检索系统"""

    def __init__(self, config_path: str = "./config/config.yaml"):
        """
        初始化系统

        Args:
            config_path: 配置文件路径
        """
        # 加载配置
        self.config = get_config(config_path)

        # 配置日志
        self._setup_logging()

        # 初始化组件
        self.vector_store = None
        self.retriever = None
        self.query_processor = None
        self.llm_client = None

        logger.info("RAG检索系统初始化完成")

    def _setup_logging(self):
        """配置日志"""
        log_level = self.config.get('logging.level', 'INFO')
        log_format = self.config.get('logging.format')
        log_file = self.config.get('logging.file')

        # 移除默认handler
        logger.remove()

        # 添加控制台输出
        logger.add(
            sys.stderr,
            format=log_format,
            level=log_level,
            colorize=True
        )

        # 添加文件输出
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            logger.add(
                log_file,
                format=log_format,
                level=log_level,
                rotation="10 MB",
                retention="7 days"
            )

    def build_index(self, excel_file: str = None):
        """
        构建索引

        Args:
            excel_file: Excel文件路径
        """
        logger.info("=" * 50)
        logger.info("开始构建索引")
        logger.info("=" * 50)

        # 获取Excel文件路径
        if excel_file is None:
            excel_file = self.config.get('data.excel_file')

        logger.info(f"Excel文件: {excel_file}")

        # 1. 加载Excel数据
        logger.info("步骤1: 加载Excel数据")
        records = load_excel_data(excel_file)
        logger.info(f"加载了 {len(records)} 条记录")

        # 2. 处理文档（增强）
        logger.info("步骤2: 处理和增强文档")
        searchable_docs = process_excel_records(records)
        logger.info(f"处理了 {len(searchable_docs)} 个文档")

        # 3. 初始化向量存储
        logger.info("步骤3: 初始化向量存储")
        self.vector_store = VectorStore(
            collection_name=self.config.get('vector_store.collection_name'),
            persist_directory=self.config.get('vector_store.persist_directory'),
            model_name=self.config.get('embedding.model_name')
        )

        # 清空现有数据
        logger.info("清空现有索引")
        self.vector_store.clear_collection()

        # 4. 向量化并存储
        logger.info("步骤4: 向量化并存储文档")
        batch_size = self.config.get('embedding.batch_size', 32)
        self.vector_store.add_documents(searchable_docs, batch_size=batch_size)

        # 5. 初始化检索器
        logger.info("步骤5: 初始化检索器")
        self.retriever = HybridRetriever(
            vector_store=self.vector_store,
            persist_directory=self.config.get('bm25.persist_directory'),
            reranker_model=self.config.get('reranker.model_name'),
            use_reranker=self.config.get('reranker.use_reranker'),
            max_candidate_results=self.config.get('retrieval.max_candidate_results', 1000),
            rerank_top_n=self.config.get('retrieval.rerank_top_n', 200)
        )

        # 6. 构建BM25索引
        logger.info("步骤6: 构建BM25索引")
        self.retriever.build_bm25_index(searchable_docs)

        logger.info("=" * 50)
        logger.info("索引构建完成！")
        logger.info("=" * 50)

    def search(self, query: str, use_llm: bool = True, page: int = 1, page_size: int = 20):
        """
        执行搜索

        Args:
            query: 查询文本
            use_llm: 是否使用LLM生成答案
            page: 当前页码（从1开始）
            page_size: 每页返回条数

        Returns:
            搜索结果（包含分页信息）
        """
        logger.info("=" * 50)
        logger.info(f"查询: {query}, 页码: {page}, 每页: {page_size}")
        logger.info("=" * 50)

        # 初始化组件（如果未初始化）
        if self.vector_store is None:
            logger.info("加载现有索引")
            self.vector_store = VectorStore(
                collection_name=self.config.get('vector_store.collection_name'),
                persist_directory=self.config.get('vector_store.persist_directory'),
                model_name=self.config.get('embedding.model_name')
            )

        if self.retriever is None:
            logger.info("初始化检索器")
            self.retriever = HybridRetriever(
                vector_store=self.vector_store,
                persist_directory=self.config.get('bm25.persist_directory'),
                reranker_model=self.config.get('reranker.model_name'),
                use_reranker=self.config.get('reranker.use_reranker'),
                max_candidate_results=self.config.get('retrieval.max_candidate_results', 1000),
                rerank_top_n=self.config.get('retrieval.rerank_top_n', 200)
            )

            # 尝试加载BM25索引
            if self.config.get('retrieval.use_fusion'):
                logger.info("尝试加载BM25索引")
                with Timer("加载BM25索引"):
                    if not self.retriever.load_bm25_index():
                        logger.warning("BM25索引加载失败，融合检索将不可用")
                        logger.warning("请先运行 build_index 构建索引")

        if self.query_processor is None:
            self.query_processor = QueryProcessor()

        # 1. 处理查询
        logger.info("步骤1: 处理查询")
        query_info = self.query_processor.process_query(query)
        logger.info(f"优化后的查询: {query_info['optimized_query']}")
        logger.info(f"关键词: {query_info['keywords']}")

        # 2. 执行检索
        logger.info("步骤2: 执行检索")
        top_k = self.config.get('retrieval.top_k', 10)
        use_fusion = self.config.get('retrieval.use_fusion', True)

        search_result = self.retriever.search(
            query=query_info['optimized_query'],
            top_k=top_k,
            use_fusion=use_fusion,
            page=page,
            page_size=page_size
        )

        # 提取结果和分页信息
        results = search_result['results']
        pagination_info = {
            'total': search_result['total'],
            'page': search_result['page'],
            'page_size': search_result['page_size'],
            'total_pages': search_result['total_pages']
        }

        logger.info(
            f"检索到 {pagination_info['total']} 个结果，当前页: {pagination_info['page']}/{pagination_info['total_pages']}")

        # 3. 使用LLM生成答案
        if use_llm:
            logger.info("步骤3: 使用LLM生成答案")

            if self.llm_client is None:
                api_key = self.config.get('llm.api_key')
                if not api_key:
                    logger.error("请在配置文件中设置LLM API密钥")
                    return {
                        'query': query,
                        'results': results,
                        'answer': None,
                        'gids': [],
                        'pagination': pagination_info
                    }

                self.llm_client = LLMInterface(
                    api_key=api_key,
                    base_url=self.config.get('llm.base_url'),
                    model=self.config.get('llm.model')
                )

            answer_result = self.llm_client.generate_answer(query, results)

            logger.info("=" * 50)
            logger.info("检索结果:")
            logger.info(f"找到 {len(answer_result['gids'])} 个符合条件的标准")
            logger.info(f"GIDs: {answer_result['gids']}")
            if 'reason' in answer_result:
                logger.info(f"原因: {answer_result['reason']}")
            logger.info("=" * 50)

            return {
                'query': query,
                'results': results,
                'answer': answer_result,
                'gids': answer_result['gids'],
                'pagination': pagination_info
            }
        else:
            # 不使用LLM，直接返回检索结果
            gids = [r['metadata']['GID'] for r in results]

            logger.info("=" * 50)
            logger.info("检索结果:")
            logger.info(f"找到 {len(gids)} 个相关标准")
            logger.info(f"GIDs: {gids}")
            logger.info("=" * 50)

            return {
                'query': query,
                'results': results,
                'gids': gids,
                'pagination': pagination_info
            }


@get_time
def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='RAG检索系统')
    parser.add_argument(
        'mode',
        choices=['build', 'search'],
        help='运行模式: build=构建索引, search=执行搜索'
    )
    parser.add_argument(
        '--config',
        default='./config/config.yaml',
        help='配置文件路径'
    )
    parser.add_argument(
        '--excel',
        help='Excel文件路径（仅build模式）'
    )
    parser.add_argument(
        '--query',
        help='查询文本（仅search模式）'
    )
    parser.add_argument(
        '--page',
        type=int,
        default=1,
        help='当前页码（从1开始，默认为1）'
    )
    parser.add_argument(
        '--page-size',
        type=int,
        default=20,
        help='每页返回条数（默认为20）'
    )
    parser.add_argument(
        '--no-llm',
        action='store_true',
        help='不使用LLM生成答案'
    )

    args = parser.parse_args()

    # 初始化系统
    system = RAGSearchSystem(config_path=args.config)

    if args.mode == 'build':
        # 构建索引
        system.build_index(excel_file=args.excel)

    elif args.mode == 'search':
        # 执行搜索
        if not args.query:
            logger.error("search模式需要提供 --query 参数")
            return

        result = system.search(
            query=args.query,
            use_llm=not args.no_llm,
            page=args.page,
            page_size=args.page_size
        )

        # 打印结果
        print("\n" + "=" * 50)
        print(f"查询: {result['query']}")
        print("=" * 50)

        # 打印分页信息
        pagination = result.get('pagination', {})
        if pagination:
            print(f"\n分页信息:")
            print(f"  当前页: {pagination['page']}/{pagination['total_pages']}")
            print(f"  每页条数: {pagination['page_size']}")
            print(f"  总结果数: {pagination['total']}")

        print(f"\n符合条件的标准GID: {result['gids']}")
        print(f"\n当前页找到 {len(result['gids'])} 个标准")
        print("=" * 50)


if __name__ == '__main__':
    main()
