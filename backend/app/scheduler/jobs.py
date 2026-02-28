"""
定时任务调度系统
"""
import asyncio
import logging
from datetime import datetime
from typing import List
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session
from ..database import SessionLocal
from ..models import Keyword, ScrapeTask, Tweet, AIAnalysis
from ..scraper.browser import BrowserManager, TwitterScraper
from ..ai.analyzer import TweetAnalyzer
import os

logger = logging.getLogger(__name__)


class ScraperScheduler:
    """爬虫调度器"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.browser_manager = None
        self.scraper = None
        self.analyzer = None

    async def initialize(self):
        """初始化浏览器和 AI 分析器"""
        try:
            # 初始化浏览器管理器
            self.browser_manager = BrowserManager()

            # 尝试连接到 CDP 或使用持久化上下文
            cdp_url = os.getenv("BROWSER_CDP_URL", "http://localhost:9222")
            user_data_dir = os.getenv("BROWSER_USER_DATA_DIR", "./browser_profile")

            # 优先使用 CDP 连接
            connected = await self.browser_manager.connect_to_cdp(cdp_url)
            if not connected:
                logger.info("CDP 连接失败，尝试使用持久化上下文")
                connected = await self.browser_manager.use_persistent_context(user_data_dir)

            if not connected:
                raise Exception("无法初始化浏览器")

            # 初始化爬虫
            self.scraper = TwitterScraper(self.browser_manager)

            # 初始化 AI 分析器
            self.analyzer = TweetAnalyzer()

            logger.info("调度器初始化成功")

        except Exception as e:
            logger.error(f"调度器初始化失败: {e}")
            raise

    def start(self):
        """启动定时任务"""
        # 从环境变量读取定时配置
        hour = int(os.getenv("SCRAPE_CRON_HOUR", "2"))
        minute = int(os.getenv("SCRAPE_CRON_MINUTE", "0"))

        # 添加定时任务：每天指定时间执行
        self.scheduler.add_job(
            self.daily_scrape_job,
            CronTrigger(hour=hour, minute=minute),
            id="daily_scrape",
            name="每日抓取任务",
            replace_existing=True
        )

        self.scheduler.start()
        logger.info(f"定时任务已启动：每天 {hour:02d}:{minute:02d} 执行抓取")

    async def daily_scrape_job(self):
        """每日抓取任务"""
        logger.info("=" * 60)
        logger.info("开始执行每日抓取任务")
        logger.info("=" * 60)

        db = SessionLocal()
        try:
            # 获取所有启用的关键词
            keywords = db.query(Keyword).filter(Keyword.enabled == True).all()

            if not keywords:
                logger.warning("没有启用的关键词，跳过抓取")
                return

            logger.info(f"找到 {len(keywords)} 个启用的关键词")

            # 逐个关键词执行抓取
            for keyword in keywords:
                await self._scrape_keyword(keyword, db)

            logger.info("每日抓取任务完成")

        except Exception as e:
            logger.error(f"每日抓取任务失败: {e}")
        finally:
            db.close()

    async def _scrape_keyword(self, keyword: Keyword, db: Session):
        """抓取单个关键词的推文"""
        logger.info(f"\n--- 开始抓取关键词: {keyword.keyword} ---")

        # 创建任务记录
        task = ScrapeTask(
            keyword_id=keyword.id,
            status="running",
            started_at=datetime.utcnow()
        )
        db.add(task)
        db.commit()

        try:
            # 抓取推文
            max_results = int(os.getenv("MAX_TWEETS_PER_KEYWORD", "50"))
            tweets = await self.scraper.search_tweets(
                keyword=keyword.keyword,
                max_results=max_results
            )

            logger.info(f"抓取到 {len(tweets)} 条推文")

            # 保存和分析推文
            important_count = 0
            for tweet_data in tweets:
                # 检查是否已存在
                existing = db.query(Tweet).filter(
                    Tweet.tweet_id == tweet_data['tweet_id']
                ).first()

                if existing:
                    logger.info(f"推文已存在，跳过: {tweet_data['tweet_id']}")
                    continue

                # AI 分析
                analysis_result = await self.analyzer.analyze_tweet(tweet_data, keyword.keyword)

                # 只保存重要的推文
                threshold = float(os.getenv("AI_IMPORTANCE_THRESHOLD", "6"))
                if analysis_result['importance_score'] >= threshold:
                    # 保存推文
                    tweet = Tweet(
                        tweet_id=tweet_data['tweet_id'],
                        author=tweet_data['author'],
                        author_handle=tweet_data.get('author_handle'),
                        content=tweet_data['content'],
                        url=tweet_data['url'],
                        published_at=tweet_data.get('published_at'),
                        likes=tweet_data['likes'],
                        retweets=tweet_data['retweets'],
                        replies=tweet_data['replies'],
                        keyword_id=keyword.id
                    )
                    db.add(tweet)
                    db.flush()  # 获取 tweet.id

                    # 保存 AI 分析结果
                    analysis = AIAnalysis(
                        tweet_id=tweet.id,
                        is_important=analysis_result['is_important'],
                        importance_score=analysis_result['importance_score'],
                        summary=analysis_result['summary'],
                        tags=analysis_result['tags'],
                        reasoning=analysis_result['reasoning']
                    )
                    db.add(analysis)

                    important_count += 1
                    logger.info(
                        f"✓ 保存重要推文 [{analysis_result['importance_score']:.1f}/10]: "
                        f"{tweet_data['author']} - {tweet_data['content'][:50]}..."
                    )
                else:
                    logger.info(
                        f"✗ 跳过低价值推文 [{analysis_result['importance_score']:.1f}/10]: "
                        f"{tweet_data['content'][:30]}..."
                    )

            db.commit()

            # 更新任务状态
            task.status = "completed"
            task.completed_at = datetime.utcnow()
            task.tweets_found = important_count
            db.commit()

            logger.info(f"✓ 关键词 '{keyword.keyword}' 抓取完成，保存 {important_count} 条重要推文")

        except Exception as e:
            logger.error(f"✗ 关键词 '{keyword.keyword}' 抓取失败: {e}")
            task.status = "failed"
            task.completed_at = datetime.utcnow()
            task.error_message = str(e)
            db.commit()

    def stop(self):
        """停止定时任务"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("定时任务已停止")

        # 关闭浏览器
        if self.browser_manager:
            asyncio.create_task(self.browser_manager.close())


# 全局调度器实例
scheduler = ScraperScheduler()


async def run_scrape_job(keyword_ids: List[int] = None):
    """
    手动触发抓取任务
    供 API 调用

    Args:
        keyword_ids: 关键词 ID 列表，为 None 则抓取所有启用的关键词
    """
    logger.info("手动触发抓取任务")

    db = SessionLocal()
    try:
        # 获取要抓取的关键词
        if keyword_ids:
            keywords = db.query(Keyword).filter(
                Keyword.id.in_(keyword_ids),
                Keyword.enabled == True
            ).all()
        else:
            keywords = db.query(Keyword).filter(Keyword.enabled == True).all()

        # 确保调度器已初始化
        if not scheduler.scraper:
            await scheduler.initialize()

        # 执行抓取
        for keyword in keywords:
            await scheduler._scrape_keyword(keyword, db)

    except Exception as e:
        logger.error(f"手动抓取失败: {e}")
    finally:
        db.close()
