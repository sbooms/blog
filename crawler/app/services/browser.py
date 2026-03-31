import asyncio
import ipaddress
import re
from urllib.parse import urlparse

import structlog
from playwright.async_api import Browser, async_playwright

from app.config import BROWSER_TIMEOUT

logger = structlog.get_logger(__name__)

MAX_CONTENT_LENGTH = 50_000

BLOCKED_HOSTNAMES = {"localhost", "backend", "db", "frontend", "crawler"}

REMOVE_SELECTORS = "script, style, nav, footer, header, aside, iframe"


def is_ssrf_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return True
        if not parsed.scheme or parsed.scheme not in ("http", "https"):
            return True
        if hostname.lower() in BLOCKED_HOSTNAMES:
            return True
        try:
            ip = ipaddress.ip_address(hostname)
            return ip.is_private or ip.is_loopback or ip.is_reserved
        except ValueError:
            pass
        return False
    except Exception:
        return True


class BrowserManager:
    def __init__(self):
        self._playwright = None
        self._browser: Browser | None = None

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        await logger.ainfo("browser_started", version=self._browser.version)

    async def stop(self):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        await logger.ainfo("browser_stopped")

    @property
    def is_connected(self) -> bool:
        return self._browser is not None and self._browser.is_connected()

    async def ensure_browser(self):
        if not self.is_connected:
            await logger.awarning("browser_reconnecting")
            await self.stop()
            await self.start()

    async def new_page(self, block_resources: bool = False):
        await self.ensure_browser()
        page = await self._browser.new_page(viewport={"width": 1280, "height": 720})
        if block_resources:
            await page.route(
                re.compile(r"\.(png|jpg|jpeg|gif|webp|svg|woff|woff2|ttf|eot|mp4|mp3|webm|ogg)$"),
                lambda route: route.abort(),
            )
        return page

    async def crawl_url(self, url: str) -> str:
        page = await self.new_page(block_resources=True)
        try:
            content = await self._navigate_and_extract(page, url)
            return content
        finally:
            await page.close()

    async def _navigate_and_extract(self, page, url: str) -> str:
        last_error = None
        for attempt in range(2):
            try:
                response = await page.goto(url, wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
                if response and response.status >= 400:
                    raise Exception(f"HTTP {response.status}")
                await page.evaluate(
                    f"document.querySelectorAll('{REMOVE_SELECTORS}').forEach(el => el.remove())"
                )
                content = await page.evaluate("""
                    () => {
                        const el = document.querySelector('article') ||
                                   document.querySelector('main') ||
                                   document.body;
                        return el ? el.innerText : '';
                    }
                """)
                content = re.sub(r"\n{3,}", "\n\n", content)
                content = re.sub(r" {2,}", " ", content).strip()
                if len(content) > MAX_CONTENT_LENGTH:
                    content = content[:MAX_CONTENT_LENGTH] + "...[truncated]"
                return content
            except Exception as e:
                last_error = e
                if attempt == 0:
                    await logger.awarning("crawl_retry", url=url, error=str(e))
                    await asyncio.sleep(2)
        raise last_error

    async def crawl_google_trends(self) -> list[dict]:
        page = await self.new_page(block_resources=False)
        try:
            await page.goto("https://trends.google.co.kr/trending?geo=KR", wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
            await page.wait_for_timeout(3000)
            items = await page.evaluate("""
                () => {
                    const results = [];
                    const rows = document.querySelectorAll('[class*="feed-item"], [class*="trending"], tr[class]');
                    let rank = 1;
                    rows.forEach(row => {
                        const text = row.innerText.trim();
                        if (text && rank <= 20) {
                            const parts = text.split('\\n').filter(p => p.trim());
                            if (parts.length > 0) {
                                results.push({
                                    keyword: parts[0].trim(),
                                    rank: rank++,
                                    traffic_volume: parts.length > 1 ? parts[1].trim() : null
                                });
                            }
                        }
                    });
                    return results;
                }
            """)
            return items[:20]
        finally:
            await page.close()

    async def crawl_naver_trends(self) -> list[dict]:
        page = await self.new_page(block_resources=False)
        try:
            await page.goto("https://datalab.naver.com/keyword/realtimeList.naver", wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
            await page.wait_for_timeout(3000)
            items = await page.evaluate("""
                () => {
                    const results = [];
                    const rows = document.querySelectorAll('.ranking_list .list_area .ranking_item, .item_box, li[class*="rank"]');
                    let rank = 1;
                    rows.forEach(row => {
                        const text = row.innerText.trim();
                        if (text && rank <= 20) {
                            results.push({
                                keyword: text.split('\\n')[0].replace(/^\\d+\\s*/, '').trim(),
                                rank: rank++,
                                category: null
                            });
                        }
                    });
                    return results;
                }
            """)
            return items[:20]
        finally:
            await page.close()

    async def crawl_twitter(self, account_url: str, max_posts: int = 10) -> list[dict]:
        page = await self.new_page(block_resources=False)
        try:
            await page.goto(account_url, wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
            await page.wait_for_timeout(3000)

            posts = []
            for _ in range(3):
                new_posts = await page.evaluate("""
                    () => {
                        const results = [];
                        const articles = document.querySelectorAll('article[data-testid="tweet"], article[role="article"]');
                        articles.forEach(article => {
                            const textEl = article.querySelector('[data-testid="tweetText"], [lang]');
                            const timeEl = article.querySelector('time');
                            const linkEl = article.querySelector('a[href*="/status/"]');
                            if (textEl) {
                                results.push({
                                    text: textEl.innerText.trim(),
                                    posted_at: timeEl ? timeEl.getAttribute('datetime') || timeEl.innerText : 'unknown',
                                    engagement: null,
                                    post_url: linkEl ? linkEl.href : ''
                                });
                            }
                        });
                        return results;
                    }
                """)

                seen_urls = {p["post_url"] for p in posts}
                for p in new_posts:
                    if p["post_url"] not in seen_urls:
                        posts.append(p)
                        seen_urls.add(p["post_url"])

                if len(posts) >= max_posts:
                    break
                await page.evaluate("window.scrollBy(0, window.innerHeight)")
                await page.wait_for_timeout(2000)

            return posts[:max_posts]
        finally:
            await page.close()


browser_manager = BrowserManager()
