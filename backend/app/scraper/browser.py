"""
Playwright 浏览器抓取模块
支持连接到预登录的浏览器或使用持久化上下文
"""
import asyncio
import random
from typing import List, Dict, Optional
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)


class BrowserManager:
    """浏览器管理器"""

    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def connect_to_cdp(self, cdp_url: str = "http://localhost:9222"):
        """
        连接到用户预先打开的浏览器（通过 CDP）

        使用方法：
        1. 用户启动 Chrome: chrome --remote-debugging-port=9222
        2. 手动登录 Twitter
        3. Python 程序连接到该浏览器

        Args:
            cdp_url: Chrome DevTools Protocol URL
        """
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.connect_over_cdp(cdp_url)

            # 使用现有的浏览器上下文
            if len(self.browser.contexts) > 0:
                self.context = self.browser.contexts[0]
                logger.info("已连接到现有浏览器上下文")
            else:
                self.context = await self.browser.new_context()
                logger.info("创建新的浏览器上下文")

            # 使用现有标签页或创建新标签页
            if len(self.context.pages) > 0:
                self.page = self.context.pages[0]
                logger.info("使用现有标签页")
            else:
                self.page = await self.context.new_page()
                logger.info("创建新标签页")

            logger.info(f"成功连接到浏览器 (CDP: {cdp_url})")
            return True

        except Exception as e:
            logger.error(f"连接浏览器失败: {e}")
            return False

    async def use_persistent_context(self, user_data_dir: str = "./browser_profile"):
        """
        使用持久化浏览器上下文
        首次运行时需要手动登录，后续自动复用登录状态

        Args:
            user_data_dir: 浏览器配置文件目录
        """
        try:
            self.playwright = await async_playwright().start()
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir,
                headless=False,  # 首次需要可见浏览器进行登录
                args=['--disable-blink-features=AutomationControlled']
            )
            self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
            logger.info(f"使用持久化上下文 (目录: {user_data_dir})")
            return True

        except Exception as e:
            logger.error(f"启动持久化上下文失败: {e}")
            return False

    async def close(self):
        """关闭浏览器连接"""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("浏览器连接已关闭")


class TwitterScraper:
    """Twitter 爬虫"""

    def __init__(self, browser_manager: BrowserManager):
        self.browser_manager = browser_manager

    async def random_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """随机延迟，模拟人类行为"""
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)

    async def human_like_scroll(self, page: Page):
        """模拟人类滚动行为"""
        scroll_distance = random.randint(300, 700)
        await page.evaluate(f"window.scrollBy(0, {scroll_distance})")
        await self.random_delay(0.5, 1.5)

    async def search_tweets(
        self,
        keyword: str,
        max_results: int = 50,
        scroll_attempts: int = 5
    ) -> List[Dict]:
        """
        搜索推文

        Args:
            keyword: 搜索关键词
            max_results: 最大结果数
            scroll_attempts: 滚动尝试次数

        Returns:
            推文数据列表
        """
        page = self.browser_manager.page
        if not page:
            logger.error("浏览器页面未初始化")
            return []

        tweets = []

        try:
            # 访问 Twitter 搜索页面
            search_url = f"https://twitter.com/search?q={keyword}&src=typed_query&f=live"
            logger.info(f"访问搜索页面: {search_url}")
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await self.random_delay(2, 4)

            # 多次滚动加载更多推文
            for attempt in range(scroll_attempts):
                logger.info(f"滚动加载推文 (第 {attempt + 1}/{scroll_attempts} 次)")

                # 提取当前页面的推文
                tweet_elements = await page.query_selector_all('article[data-testid="tweet"]')
                logger.info(f"找到 {len(tweet_elements)} 条推文元素")

                for element in tweet_elements:
                    try:
                        tweet_data = await self._extract_tweet_data(element, page)
                        if tweet_data and tweet_data['tweet_id'] not in [t['tweet_id'] for t in tweets]:
                            tweets.append(tweet_data)
                            logger.info(f"提取推文: {tweet_data['author']} - {tweet_data['content'][:50]}...")

                            if len(tweets) >= max_results:
                                logger.info(f"已达到最大结果数: {max_results}")
                                return tweets

                    except Exception as e:
                        logger.warning(f"提取推文失败: {e}")
                        continue

                # 滚动加载更多
                await self.human_like_scroll(page)
                await self.random_delay(2, 4)

            logger.info(f"搜索完成，共提取 {len(tweets)} 条推文")
            return tweets

        except Exception as e:
            logger.error(f"搜索推文失败: {e}")
            return tweets

    async def _extract_tweet_data(self, element, page: Page) -> Optional[Dict]:
        """
        从推文元素中提取数据

        Args:
            element: 推文 DOM 元素
            page: Playwright Page 对象

        Returns:
            推文数据字典
        """
        try:
            # 提取推文 ID（从链接中获取）
            tweet_link_element = await element.query_selector('a[href*="/status/"]')
            if not tweet_link_element:
                return None

            tweet_link = await tweet_link_element.get_attribute('href')
            tweet_id = tweet_link.split('/status/')[-1].split('?')[0] if '/status/' in tweet_link else None

            # 提取作者信息
            author_element = await element.query_selector('[data-testid="User-Name"]')
            author = await author_element.inner_text() if author_element else "Unknown"

            # 提取推文内容
            content_element = await element.query_selector('[data-testid="tweetText"]')
            content = await content_element.inner_text() if content_element else ""

            # 提取互动数据
            likes = await self._extract_metric(element, 'like')
            retweets = await self._extract_metric(element, 'retweet')
            replies = await self._extract_metric(element, 'reply')

            # 构建推文 URL
            tweet_url = f"https://twitter.com{tweet_link}" if tweet_link else ""

            return {
                'tweet_id': tweet_id,
                'author': author.split('\n')[0] if '\n' in author else author,
                'author_handle': author.split('\n')[1] if '\n' in author else None,
                'content': content,
                'url': tweet_url,
                'published_at': None,  # Twitter 不直接显示精确时间戳，需要额外解析
                'likes': likes,
                'retweets': retweets,
                'replies': replies,
            }

        except Exception as e:
            logger.warning(f"提取推文数据失败: {e}")
            return None

    async def _extract_metric(self, element, metric_type: str) -> int:
        """提取互动指标（点赞、转发、回复数）"""
        try:
            selector_map = {
                'like': '[data-testid="like"]',
                'retweet': '[data-testid="retweet"]',
                'reply': '[data-testid="reply"]',
            }

            selector = selector_map.get(metric_type)
            if not selector:
                return 0

            metric_element = await element.query_selector(selector)
            if not metric_element:
                return 0

            # 获取 aria-label 属性（如 "15 Likes"）
            aria_label = await metric_element.get_attribute('aria-label')
            if aria_label:
                # 提取数字
                numbers = ''.join(filter(lambda x: x.isdigit() or x == '.', aria_label))
                return int(float(numbers)) if numbers else 0

            return 0

        except Exception:
            return 0
