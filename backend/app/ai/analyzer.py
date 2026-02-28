"""
AI 智能分析模块
使用 Claude API 分析推文的重要性、提取摘要和标签
"""
import json
import logging
from typing import Dict, List, Optional
from anthropic import Anthropic
import os
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class TweetAnalyzer:
    """推文 AI 分析器"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初始化 AI 分析器

        Args:
            api_key: Anthropic API Key，如果为 None 则从环境变量读取
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("未找到 ANTHROPIC_API_KEY，请在 .env 文件中配置")

        self.client = Anthropic(api_key=self.api_key)
        self.model = "claude-sonnet-4-6"

    async def analyze_tweet(self, tweet: Dict, keyword: str) -> Dict:
        """
        分析单条推文

        Args:
            tweet: 推文数据字典
            keyword: 搜索关键词

        Returns:
            AI 分析结果字典
        """
        try:
            prompt = self._build_analysis_prompt(tweet, keyword)
            logger.info(f"开始分析推文: {tweet.get('tweet_id', 'unknown')}")

            response = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}]
            )

            # 解析 AI 返回结果
            result_text = response.content[0].text
            result = self._parse_ai_response(result_text)

            logger.info(
                f"推文分析完成 - 重要性: {result['is_important']}, "
                f"评分: {result['importance_score']}"
            )

            return result

        except Exception as e:
            logger.error(f"推文分析失败: {e}")
            # 返回默认结果
            return {
                'is_important': False,
                'importance_score': 1.0,
                'summary': None,
                'tags': [],
                'reasoning': f"分析失败: {str(e)}"
            }

    async def batch_analyze(
        self,
        tweets: List[Dict],
        keyword: str,
        batch_size: int = 5
    ) -> List[Dict]:
        """
        批量分析推文

        Args:
            tweets: 推文列表
            keyword: 搜索关键词
            batch_size: 每批处理的推文数量

        Returns:
            AI 分析结果列表
        """
        results = []

        # 分批处理
        for i in range(0, len(tweets), batch_size):
            batch = tweets[i:i + batch_size]
            logger.info(f"批量分析推文 {i + 1}-{i + len(batch)}/{len(tweets)}")

            for tweet in batch:
                result = await self.analyze_tweet(tweet, keyword)
                results.append(result)

        return results

    def _build_analysis_prompt(self, tweet: Dict, keyword: str) -> str:
        """构建分析提示词"""
        return f"""请分析以下 Twitter 推文是否是关于"{keyword}"的重要信息。

**推文信息**：
- 作者：{tweet.get('author', 'Unknown')}
- 内容：{tweet.get('content', '')}
- 互动数据：点赞 {tweet.get('likes', 0)}，转发 {tweet.get('retweets', 0)}，回复 {tweet.get('replies', 0)}
- URL：{tweet.get('url', '')}

**评估标准**：
1. **相关性**：是否与"{keyword}"高度相关？
2. **信息价值**：是否包含有价值的信息？
   - 重大新闻、产品发布、技术突破
   - 行业趋势、深度见解、独家消息
   - 知名人士/机构的重要观点
3. **排除标准**：
   - 广告、营销推广、垃圾信息
   - 无关内容、闲聊、表情包
   - 重复内容、低质量讨论

**评分指南**（1-10）：
- 9-10：重大新闻/突破性信息，必须关注
- 7-8：有价值的见解/趋势，值得关注
- 5-6：一般信息，可能有点参考价值
- 3-4：相关但价值有限
- 1-2：低价值或无关内容

**输出要求**：
请以 JSON 格式返回分析结果，包含以下字段：
```json
{{
  "is_important": true/false,  // 是否重要（评分 >= 6 为 true）
  "importance_score": 7.5,     // 重要性评分（1-10，保留一位小数）
  "summary": "一句话摘要",      // 15-30 字的核心内容摘要
  "tags": ["标签1", "标签2", "标签3"],  // 3-5 个相关标签
  "reasoning": "判断理由"       // 30-50 字的判断依据
}}
```

**注意**：
1. 只返回 JSON，不要包含其他内容
2. 评分要客观准确，不要虚高或虚低
3. 摘要要精炼，抓住核心信息
4. 标签要有代表性，便于分类和检索
"""

    def _parse_ai_response(self, response_text: str) -> Dict:
        """
        解析 AI 返回的 JSON 结果

        Args:
            response_text: AI 返回的文本

        Returns:
            解析后的字典
        """
        try:
            # 提取 JSON 部分
            # AI 可能返回带有 markdown 代码块的 JSON
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                json_text = response_text[start:end].strip()
            elif '```' in response_text:
                start = response_text.find('```') + 3
                end = response_text.find('```', start)
                json_text = response_text[start:end].strip()
            else:
                # 查找第一个 { 和最后一个 }
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_text = response_text[start:end] if start != -1 and end > start else response_text

            # 解析 JSON
            result = json.loads(json_text)

            # 验证必需字段
            required_fields = ['is_important', 'importance_score', 'summary', 'tags', 'reasoning']
            for field in required_fields:
                if field not in result:
                    logger.warning(f"AI 返回结果缺少字段: {field}")
                    result[field] = self._get_default_value(field)

            # 确保类型正确
            result['is_important'] = bool(result['is_important'])
            result['importance_score'] = float(result['importance_score'])
            result['tags'] = result['tags'] if isinstance(result['tags'], list) else []

            return result

        except json.JSONDecodeError as e:
            logger.error(f"解析 AI 返回的 JSON 失败: {e}")
            logger.error(f"原始返回: {response_text}")
            # 返回默认值
            return {
                'is_important': False,
                'importance_score': 1.0,
                'summary': None,
                'tags': [],
                'reasoning': f"解析失败: {str(e)}"
            }

    def _get_default_value(self, field: str):
        """获取字段的默认值"""
        defaults = {
            'is_important': False,
            'importance_score': 1.0,
            'summary': None,
            'tags': [],
            'reasoning': "未提供"
        }
        return defaults.get(field)
