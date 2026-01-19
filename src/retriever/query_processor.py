"""
查询优化模块
实现Query Transformation策略，优化用户查询
"""
import re
from difflib import SequenceMatcher
from typing import List, Set, Dict

import jieba
from loguru import logger


class QueryProcessor:
    """查询处理器"""

    def __init__(self, use_domain_filter: bool = True, similarity_threshold: float = 0.6):
        """
        初始化查询处理器

        Args:
            use_domain_filter: 是否启用领域术语过滤
            similarity_threshold: 相似度阈值（0-1），高于此值才保留关键词
        """
        # 加载jieba分词
        jieba.setLogLevel(jieba.logging.INFO)
        logger.info("初始化查询处理器")

        self.use_domain_filter = use_domain_filter
        self.similarity_threshold = similarity_threshold

        # 定义同义词映射（可扩展）
        self.synonyms = {
            '检验': ['检测', '测试', '试验'],
            '标准': ['规范', '规定', '要求'],
            '范围': ['适用范围', '应用范围'],
            '包含': ['包括', '涵盖', '含有'],
        }

        # 停用词列表
        self.stopwords = self._load_stopwords()

        # 中国国家标准领域相关术语库
        self.domain_terms = self._load_domain_terms()

        logger.info(f"领域术语过滤: {'启用' if use_domain_filter else '禁用'}, 相似度阈值: {similarity_threshold}")

    def _load_stopwords(self) -> Set[str]:
        """加载停用词"""
        # 基础停用词
        basic_stopwords = {
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人',
            '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去',
            '你', '会', '着', '没有', '看', '好', '自己', '这', '吗', '哪个'
        }

        # 疑问词和连接词
        question_words = {
            '什么', '哪些', '哪个', '怎么', '如何', '为什么', '多少',
            '几个', '哪里', '何时', '谁', '怎样', '吗', '呢', '吧'
        }

        # 标准检索场景的常见词（这些词通常不是核心检索词）
        domain_stopwords = {
            '标准', '规范', '相关', '有关', '关于', '涉及', '包括',
            '包含', '含有', '涵盖', '适用', '应用', '方面', '领域',
            '内容', '要求', '规定', '文件', '文档', '资料'
        }

        # 合并所有停用词
        stopwords = basic_stopwords | question_words | domain_stopwords

        return stopwords

    def _load_domain_terms(self) -> Set[str]:
        """
        加载中国国家标准领域相关术语库
        包含各行业、材料、工艺、检测等专业术语
        """
        domain_terms = {
            # 材料类
            '金属', '非金属', '合金', '钢材', '铝材', '铜材', '塑料', '橡胶',
            '陶瓷', '玻璃', '复合材料', '纤维', '树脂', '涂料', '油漆',
            '胶粘剂', '密封剂', '压敏胶', '胶粘制品', '粘合剂',

            # 行业领域
            '石油', '化工', '石油化工', '机械', '电气', '电子', '建筑', '交通',
            '汽车', '航空', '航天', '船舶', '铁路', '能源', '电力', '煤炭',
            '冶金', '纺织', '食品', '医药', '环保', '安全', '消防',

            # 设备部件
            '阀门', '泵', '压缩机', '容器', '管道', '法兰', '密封件', '轴承',
            '齿轮', '螺栓', '螺母', '垫片', '弹簧', '电机', '变压器', '开关',
            '传感器', '仪表', '控制器', '执行器',

            # 阀门类型
            '闸阀', '截止阀', '球阀', '蝶阀', '止回阀', '旋塞阀', '调节阀',
            '安全阀', '减压阀', '疏水阀', '隔膜阀', '柱塞阀',

            # 密封类型
            '密封', '密封副', '密封圈', '密封面', '金属密封', '软密封',
            '弹性密封', '机械密封', '填料密封', '垫片密封',

            # 检测检验
            '检验', '检测', '测试', '试验', '实验', '化验', '分析', '监测',
            '探伤', '无损检测', '射线检测', '超声检测', '磁粉检测', '渗透检测',
            '硬度测试', '拉伸试验', '冲击试验', '疲劳试验', '腐蚀试验',

            # 试验类型
            '压力试验', '气密试验', '水压试验', '耐压试验', '泄漏试验',
            '密封试验', '上密封', '低压密封', '高压密封', '壳体试验',
            '双截断', '排放', '排放密封', '性能试验', '寿命试验',

            # 工艺方法
            '焊接', '铸造', '锻造', '冲压', '切削', '热处理', '表面处理',
            '喷涂', '电镀', '氧化', '钝化', '磷化', '喷砂', '抛光',

            # 性能指标
            '强度', '硬度', '韧性', '塑性', '刚度', '耐磨', '耐腐蚀', '耐热',
            '耐寒', '耐压', '抗拉', '抗压', '抗弯', '抗冲击', '疲劳',
            '导电', '绝缘', '导热', '阻燃', '防爆', '防水', '防尘',

            # 技术参数
            '压力', '温度', '流量', '速度', '功率', '电压', '电流', '频率',
            '尺寸', '公差', '精度', '粗糙度', '直径', '厚度', '长度', '重量',

            # 质量管理
            '质量', '合格', '不合格', '缺陷', '瑕疵', '裂纹', '气孔', '夹杂',
            '变形', '腐蚀', '磨损', '老化', '失效', '损坏',

            # 标准相关
            '技术条件', '技术要求', '技术规范', '验收', '交付', '出厂',
            '型号', '规格', '等级', '类别', '分类', '代号', '标记', '标识',

            # 安全环保
            '安全', '危险', '风险', '防护', '保护', '泄漏', '爆炸', '火灾',
            '毒性', '污染', '排放', '废气', '废水', '废渣', '噪声', '振动',

            # 生产制造
            '生产', '制造', '加工', '装配', '安装', '调试', '维修', '保养',
            '更换', '改造', '升级', '报废', '回收',

            # 文档术语
            '术语', '定义', '符号', '代号', '缩写', '图样', '图纸', '说明书',
            '手册', '指南', '规程', '细则', '办法', '条例',

            # 组织机构
            '国标', '行标', '企标', '地标', 'GB', 'GB/T', 'HG', 'JB', 'SH',
            'ISO', 'IEC', 'ASTM', 'API', 'ASME', 'DIN', 'JIS',
        }

        return domain_terms

    def _calculate_similarity(self, word1: str, word2: str) -> float:
        """
        计算两个词的相似度

        Args:
            word1: 词1
            word2: 词2

        Returns:
            float: 相似度分数 (0-1)
        """
        # 完全匹配
        if word1 == word2:
            return 1.0

        # 包含关系（一个词包含另一个词）
        if word1 in word2 or word2 in word1:
            return 0.8

        # 使用SequenceMatcher计算字符串相似度
        matcher = SequenceMatcher(None, word1, word2)
        return matcher.ratio()

    def _is_domain_relevant(self, keyword: str) -> bool:
        """
        判断关键词是否与领域相关

        Args:
            keyword: 关键词

        Returns:
            bool: 是否相关
        """
        # 如果不启用领域过滤，直接返回True
        if not self.use_domain_filter:
            return True

        # 完全匹配领域术语
        if keyword in self.domain_terms:
            return True

        # 计算与所有领域术语的最大相似度
        max_similarity = 0.0
        for term in self.domain_terms:
            similarity = self._calculate_similarity(keyword, term)
            max_similarity = max(max_similarity, similarity)

            # 如果找到足够高的相似度，提前返回
            if max_similarity >= self.similarity_threshold:
                return True

        # 记录被过滤的关键词
        if max_similarity < self.similarity_threshold:
            logger.debug(
                f"关键词 '{keyword}' 与领域术语相似度过低 ({max_similarity:.2f} < {self.similarity_threshold})，已过滤")

        return max_similarity >= self.similarity_threshold

    def process_query(self, query: str) -> dict[str, any]:
        """
        处理查询，提取关键信息

        Args:
            query: 原始查询

        Returns:
            Dict: 处理后的查询信息
        """
        # 清洗查询
        cleaned_query = self._clean_query(query)

        # 提取关键词
        keywords = self._extract_keywords(cleaned_query)

        # 查询扩展
        expanded_keywords = self._expand_keywords(keywords)

        # 生成优化后的查询
        optimized_query = self._build_optimized_query(cleaned_query, expanded_keywords)

        return {
            'original_query': query,
            'cleaned_query': cleaned_query,
            'keywords': keywords,
            'expanded_keywords': expanded_keywords,
            'optimized_query': optimized_query
        }

    def _clean_query(self, query: str) -> str:
        """
        清洗查询文本

        Args:
            query: 原始查询

        Returns:
            str: 清洗后的查询
        """
        # 去除多余空格
        query = ' '.join(query.split())

        # 去除特殊字符（保留中文、英文、数字）
        query = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', query)

        return query.strip()

    def _extract_keywords(self, query: str) -> List[str]:
        """
        提取关键词，并进行领域相关性过滤

        Args:
            query: 查询文本

        Returns:
            List[str]: 关键词列表
        """
        # 使用jieba分词
        words = jieba.cut(query)

        # 第一步：基础过滤（停用词、长度、数字等）
        basic_filtered = []
        for word in words:
            word = word.strip()
            # 过滤条件：
            # 1. 不在停用词列表中
            # 2. 长度大于1（过滤单字，除非是重要的专业术语）
            # 3. 不是纯数字或纯标点
            if (word not in self.stopwords and
                    len(word) > 1 and
                    not word.isdigit() and
                    not word.isspace()):
                basic_filtered.append(word)

        # 第二步：领域相关性过滤
        domain_filtered = []
        for keyword in basic_filtered:
            if self._is_domain_relevant(keyword):
                domain_filtered.append(keyword)
            else:
                logger.info(f"关键词 '{keyword}' 与标准领域相关性不足，已过滤")

        # 第三步：去重并保持顺序
        seen = set()
        unique_keywords = []
        for keyword in domain_filtered:
            if keyword not in seen:
                seen.add(keyword)
                unique_keywords.append(keyword)

        return unique_keywords

    def _expand_keywords(self, keywords: List[str]) -> List[str]:
        """
        扩展关键词（添加同义词）

        Args:
            keywords: 原始关键词列表

        Returns:
            List[str]: 扩展后的关键词列表
        """
        expanded = set(keywords)

        for keyword in keywords:
            if keyword in self.synonyms:
                expanded.update(self.synonyms[keyword])

        return list(expanded)

    def _build_optimized_query(
            self,
            cleaned_query: str,
            expanded_keywords: List[str]
    ) -> str:
        """
        构建优化后的查询

        Args:
            cleaned_query: 清洗后的查询
            expanded_keywords: 扩展后的关键词

        Returns:
            str: 优化后的查询
        """
        # 组合原始查询和扩展关键词
        # 原始查询权重更高
        optimized = f"{cleaned_query} {' '.join(expanded_keywords)}"

        return optimized

    def extract_entities(self, query: str) -> dict[str, List[str]]:
        """
        提取查询中的实体信息
        用于更精确的检索

        Args:
            query: 查询文本

        Returns:
            Dict: 实体信息
        """
        entities = {
            'test_types': [],  # 试验类型
            'standards': [],  # 标准编号
            'keywords': []  # 其他关键词
        }

        # 提取试验类型（包含"试验"、"测试"、"检验"的词组）
        test_pattern = r'[\u4e00-\u9fff]+(?:试验|测试|检验)'
        test_types = re.findall(test_pattern, query)
        entities['test_types'] = test_types

        # 提取标准编号（如GB/T 12345-2020）
        std_pattern = r'[A-Z]{2,}/[A-Z]\s*\d+(?:\.\d+)?-\d{4}'
        standards = re.findall(std_pattern, query)
        entities['standards'] = standards

        # 提取其他关键词
        keywords = self._extract_keywords(query)
        entities['keywords'] = keywords

        return entities


def process_user_query(
        query: str,
        use_domain_filter: bool = True,
        similarity_threshold: float = 0.6
) -> dict[str, any]:
    """
    便捷函数：处理用户查询

    Args:
        query: 用户查询
        use_domain_filter: 是否启用领域术语过滤
        similarity_threshold: 相似度阈值

    Returns:
        Dict: 处理后的查询信息
    """
    processor = QueryProcessor(
        use_domain_filter=use_domain_filter,
        similarity_threshold=similarity_threshold
    )
    return processor.process_query(query)
