"""
LLM答案生成模块
将检索结果提交给LLM，生成最终答案
"""
import json
from typing import List, Dict

from loguru import logger
from openai import OpenAI


class LLMInterface:
    """LLM接口"""

    def __init__(
            self,
            api_key: str,
            base_url: str = "https://api.openai.com/v1",
            model: str = "glm-4.7"
    ):
        """
        初始化LLM接口

        Args:
            api_key: API密钥
            base_url: API基础URL
            model: 模型名称
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        logger.info(f"初始化LLM接口，模型: {model}")

    def generate_answer(
            self,
            query: str,
            retrieved_docs: List[dict[str, any]],
            return_gids_only: bool = True
    ) -> dict[str, any]:
        """
        生成答案

        Args:
            query: 用户查询
            retrieved_docs: 检索到的文档列表
            return_gids_only: 是否只返回GID列表

        Returns:
            Dict: 包含答案和相关信息
        """
        if not retrieved_docs:
            return {
                'answer': '未找到相关标准',
                'gids': [],
                'confidence': 0.0
            }

        # 构建上下文
        context = self._build_context(retrieved_docs)

        # 构建提示词
        prompt = self._build_prompt(query, context, return_gids_only)

        # 调用LLM
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的标准文档检索助手。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # 降低温度以提高准确性
                max_tokens=1000
            )

            answer_text = response.choices[0].message.content.strip()

            # 解析答案
            result = self._parse_answer(answer_text, retrieved_docs)
            response_json = json.dumps(result)
            logger.info(f"LLM返回的答案：\n{response_json}")
            logger.info(f"LLM生成答案完成，找到 {len(result['gids'])} 个相关标准")

            return result

        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            return {
                'answer': f'LLM调用失败: {str(e)}',
                'gids': [],
                'confidence': 0.0
            }

    def _build_context(self, retrieved_docs: List[dict[str, any]]) -> str:
        """
        构建上下文

        Args:
            retrieved_docs: 检索到的文档

        Returns:
            str: 上下文文本
        """
        context_parts = []

        for i, doc in enumerate(retrieved_docs, 1):
            metadata = doc.get('metadata', {})
            gid = metadata.get('GID', 'Unknown')
            std_number = metadata.get('stdNumber', 'Unknown')
            cn_name = metadata.get('CnName', 'Unknown')
            original_range = metadata.get('original_range', doc.get('document', ''))

            context_parts.append(
                f"【标准{i}】\n"
                f"GID: {gid}\n"
                f"标准编号: {std_number}\n"
                f"标准名称: {cn_name}\n"
                f"标准范围:\n{original_range}\n"
            )

        return "\n---\n".join(context_parts)

    def _build_prompt(
            self,
            query: str,
            context: str,
            return_gids_only: bool
    ) -> str:
        """
        构建提示词

        Args:
            query: 用户查询
            context: 上下文
            return_gids_only: 是否只返回GID

        Returns:
            str: 提示词
        """
        if return_gids_only:
            prompt = f"""请根据以下标准信息，判断哪些标准符合用户的查询要求。

用户查询：{query}

标准信息：
{context}

要求：
1. 仔细阅读每个标准的范围和内容
2. 判断哪些标准**完全符合**用户查询的要求
3. 只返回符合要求的标准的GID，以JSON格式返回,注意：不要包含任何其他文本，包括不要用```json或```包围。
4. 如果没有完全符合的标准，返回空列表
5. 优先考虑准确率，宁可少返回也不要返回不相关的标准

返回格式（JSON）：
{{
    "gids": ["GID1", "GID2", ...],
    "reason": "简要说明为什么这些标准符合要求"
}}
"""
        else:
            prompt = f"""请根据以下标准信息，回答用户的查询。

用户查询：{query}

标准信息：
{context}

要求：
1. 仔细阅读每个标准的范围和内容
2. 给出详细的回答，说明哪些标准符合要求以及原因
3. 列出所有符合要求的标准的GID、标准编号和标准名称
4. 如果没有符合的标准，明确说明
5. 返回内容必须是JSON格式字符串，包含"gids"、"reason"2个字段，不要包含任何其他文本，包括不要用```json或```包围。
"""

        return prompt

    def _parse_answer(
            self,
            answer_text: str,
            retrieved_docs: List[dict[str, any]]
    ) -> dict[str, any]:
        """
        解析LLM答案

        Args:
            answer_text: LLM返回的文本
            retrieved_docs: 检索到的文档

        Returns:
            Dict: 解析后的结果
        """
        # 尝试解析JSON格式
        try:
            answer_text = answer_text.replace("<think>", "").replace("</think>", "").strip()
            # 查找JSON部分
            json_start = answer_text.find('{')
            json_end = answer_text.rfind('}') + 1

            if json_start != -1 and json_end > json_start:
                json_str = answer_text[json_start:json_end]
                parsed = json.loads(json_str)

                gids = parsed.get('gids', [])
                reason = parsed.get('reason', '')

                return {
                    'answer': answer_text,
                    'gids': gids,
                    'reason': reason,
                    'confidence': self._calculate_confidence(gids, retrieved_docs)
                }
        except json.JSONDecodeError:
            logger.warning("无法解析JSON格式的答案，尝试提取GID")

        # 如果JSON解析失败，尝试从文本中提取GID
        gids = self._extract_gids_from_text(answer_text, retrieved_docs)

        return {
            'answer': answer_text,
            'gids': gids,
            'confidence': self._calculate_confidence(gids, retrieved_docs)
        }

    def _extract_gids_from_text(
            self,
            text: str,
            retrieved_docs: List[dict[str, any]]
    ) -> List[str]:
        """
        从文本中提取GID

        Args:
            text: 文本
            retrieved_docs: 检索到的文档

        Returns:
            List[str]: GID列表
        """
        gids = []
        for doc in retrieved_docs:
            gid = doc.get('metadata', {}).get('GID', '')
            if gid and gid in text:
                gids.append(gid)

        return gids

    def _calculate_confidence(
            self,
            gids: List[str],
            retrieved_docs: List[dict[str, any]]
    ) -> float:
        """
        计算置信度

        Args:
            gids: 返回的GID列表
            retrieved_docs: 检索到的文档

        Returns:
            float: 置信度分数
        """
        if not gids:
            return 0.0

        # 基于检索分数计算置信度
        total_score = 0.0
        count = 0

        for gid in gids:
            for doc in retrieved_docs:
                if doc.get('metadata', {}).get('GID') == gid:
                    # 优先使用rerank_score，其次是fused_score，最后是score
                    score = doc.get('rerank_score') or doc.get('fused_score') or doc.get('score', 0)
                    total_score += score
                    count += 1
                    break

        if count == 0:
            return 0.0

        avg_score = total_score / count
        return min(avg_score, 1.0)


def query_with_llm(
        query: str,
        retrieved_docs: List[dict[str, any]],
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-3.5-turbo"
) -> dict[str, any]:
    """
    便捷函数：使用LLM查询

    Args:
        query: 用户查询
        retrieved_docs: 检索到的文档
        api_key: API密钥
        base_url: API基础URL
        model: 模型名称

    Returns:
        Dict: 答案结果
    """
    llm = LLMInterface(api_key=api_key, base_url=base_url, model=model)
    return llm.generate_answer(query, retrieved_docs)
