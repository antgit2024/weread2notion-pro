import calendar
from datetime import datetime
from datetime import timedelta
import hashlib
import os
import re
import requests
import base64
import time
import random
import threading
import collections
from typing import Optional
from weread2notionpro.config  import (
    RICH_TEXT,
    URL,
    RELATION,
    NUMBER,
    DATE,
    FILES,
    STATUS,
    TITLE,
    SELECT,
)
import pendulum

MAX_LENGTH = (
    1024  # NOTION 2000个字符限制https://developers.notion.com/reference/request-limits
)


def get_heading(level, content):
    if level == 1:
        heading = "heading_1"
    elif level == 2:
        heading = "heading_2"
    else:
        heading = "heading_3"
    return {
        "type": heading,
        heading: {
            "rich_text": [
                {
                    "type": "text",
                    "text": {
                        "content": content[:MAX_LENGTH],
                    },
                }
            ],
            "color": "default",
            "is_toggleable": False,
        },
    }


def get_table_of_contents():
    """获取目录"""
    return {"type": "table_of_contents", "table_of_contents": {"color": "default"}}


def get_title(content):
    return {"title": [{"type": "text", "text": {"content": content[:MAX_LENGTH]}}]}


def get_rich_text(content):
    return {"rich_text": [{"type": "text", "text": {"content": content[:MAX_LENGTH]}}]}


def get_url(url):
    return {"url": url}


def get_file(url):
    return {"files": [{"type": "external", "name": "Cover", "external": {"url": url}}]}


def get_multi_select(names):
    return {"multi_select": [{"name": name} for name in names]}


def get_relation(ids):
    return {"relation": [{"id": id} for id in ids]}


def get_date(start, end=None):
    return {
        "date": {
            "start": start,
            "end": end,
            "time_zone": "Asia/Shanghai",
        }
    }


def get_icon(url):
    return {"type": "external", "external": {"url": url}}


def get_select(name):
    return {"select": {"name": name}}


def get_number(number):
    return {"number": number}


def get_quote(content):
    return {
        "type": "quote",
        "quote": {
            "rich_text": [
                {
                    "type": "text",
                    "text": {"content": content[:MAX_LENGTH]},
                }
            ],
            "color": "default",
        },
    }


def get_block(content,type,show_color, style, colorStyle, reviewId):
    color = "default"
    if show_color:
        # 根据划线颜色设置文字的颜色
        if colorStyle == 1:
            color = "red"
        elif colorStyle == 2:
            color = "purple"
        elif colorStyle == 3:
            color = "blue"
        elif colorStyle == 4:
            color = "green"
        elif colorStyle == 5:
            color = "yellow"
    block = {
        "type": type,
        type: {
            "rich_text": [
                {
                    "type": "text",
                    "text": {
                        "content": content[:MAX_LENGTH],
                    },
                }
            ],
            "color": color,
        },
    }
    if(type=="callout"):
        # 根据不同的划线样式设置不同的emoji 直线type=0 背景颜色是1 波浪线是2
        emoji = "〰️"
        if style == 0:
            emoji = "💡"
        elif style == 1:
            emoji = "⭐"
        # 如果reviewId不是空说明是笔记
        if reviewId != None:
            emoji = "✍️"
        print(f"emoji = {emoji}")
        block[type]["icon"] = {"emoji": emoji}
    print(f"block = {block}")
    return block


def get_rich_text_from_result(result, name):
    return result.get("properties").get(name).get("rich_text")[0].get("plain_text")


def get_number_from_result(result, name):
    return result.get("properties").get(name).get("number")


def format_time(time):
    """将秒格式化为 xx时xx分格式"""
    result = ""
    hour = time // 3600
    if hour > 0:
        result += f"{hour}时"
    minutes = time % 3600 // 60
    if minutes > 0:
        result += f"{minutes}分"
    return result


def format_date(date, format="%Y-%m-%d %H:%M:%S"):
    return date.strftime(format)


def timestamp_to_date(timestamp):
    """时间戳转化为date"""
    return datetime.utcfromtimestamp(timestamp) + timedelta(hours=8)


def get_first_and_last_day_of_month(date):
    # 获取给定日期所在月的第一天
    first_day = date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # 获取给定日期所在月的最后一天
    _, last_day_of_month = calendar.monthrange(date.year, date.month)
    last_day = date.replace(
        day=last_day_of_month, hour=0, minute=0, second=0, microsecond=0
    )

    return first_day, last_day


def get_first_and_last_day_of_year(date):
    # 获取给定日期所在年的第一天
    first_day = date.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    # 获取给定日期所在年的最后一天
    last_day = date.replace(month=12, day=31, hour=0, minute=0, second=0, microsecond=0)

    return first_day, last_day


def get_first_and_last_day_of_week(date):
    # 获取给定日期所在周的第一天（星期一）
    first_day_of_week = (date - timedelta(days=date.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    # 获取给定日期所在周的最后一天（星期日）
    last_day_of_week = first_day_of_week + timedelta(days=6)

    return first_day_of_week, last_day_of_week

def get_properties(dict1, dict2):
    properties = {}
    for key, value in dict1.items():
        type = dict2.get(key)
        if value == None:
            continue
        property = None
        if type == TITLE:
            property = {
                "title": [{"type": "text", "text": {"content": value[:MAX_LENGTH]}}]
            }
        elif type == RICH_TEXT:
            property = {
                "rich_text": [{"type": "text", "text": {"content": value[:MAX_LENGTH]}}]
            }
        elif type == NUMBER:
            property = {"number": value}
        elif type == STATUS:
            property = {"status": {"name": value}}
        elif type == FILES:
            property = {
                "files": [
                    {"type": "external", "name": "Cover", "external": {"url": value}}
                ]
            }
        elif type == DATE:
            property = {
                "date": {
                    "start": pendulum.from_timestamp(
                        value, tz="Asia/Shanghai"
                    ).to_datetime_string(),
                    "time_zone": "Asia/Shanghai",
                }
            }
        elif type == URL:
            property = {"url": value}
        elif type == SELECT:
            property = {"select": {"name": value}}
        elif type == RELATION:
            property = {"relation": [{"id": id} for id in value]}
        if property:
            properties[key] = property
    return properties


def get_property_value(property):
    """从Property中获取值"""
    type = property.get("type")
    content = property.get(type)
    if content is None:
        return None
    if type == "title" or type == "rich_text":
        if len(content) > 0:
            return content[0].get("plain_text")
        else:
            return None
    elif type == "status" or type == "select":
        return content.get("name")
    elif type == "files":
        # 不考虑多文件情况
        if len(content) > 0 and content[0].get("type") == "external":
            return content[0].get("external").get("url")
        else:
            return None
    elif type == "date":
        return str_to_timestamp(content.get("start"))
    else:
        return content




def str_to_timestamp(date):
    if date == None:
        return 0
    dt = pendulum.parse(date)
    # 获取时间戳
    return int(dt.timestamp())


upload_url = "https://wereadassets.malinkang.com/"


def upload_image(folder_path, filename, file_path):
    # 将文件内容编码为Base64
    with open(file_path, "rb") as file:
        content_base64 = base64.b64encode(file.read()).decode("utf-8")

    # 构建请求的JSON数据
    data = {"file": content_base64, "filename": filename, "folder": folder_path}

    response = requests.post(upload_url, json=data)

    if response.status_code == 200:
        print("File uploaded successfully.")
        return response.text
    else:
        return None


def url_to_md5(url):
    # 创建一个md5哈希对象
    md5_hash = hashlib.md5()

    # 对URL进行编码，准备进行哈希处理
    # 默认使用utf-8编码
    encoded_url = url.encode("utf-8")

    # 更新哈希对象的状态
    md5_hash.update(encoded_url)

    # 获取十六进制的哈希表示
    hex_digest = md5_hash.hexdigest()

    return hex_digest


def download_image(url, save_dir="cover"):
    # 确保目录存在，如果不存在则创建
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    file_name = url_to_md5(url) + ".jpg"
    save_path = os.path.join(save_dir, file_name)

    # 检查文件是否已经存在，如果存在则不进行下载
    if os.path.exists(save_path):
        print(f"File {file_name} already exists. Skipping download.")
        return save_path

    response = requests.get(url, stream=True)
    if response.status_code == 200:
        with open(save_path, "wb") as file:
            for chunk in response.iter_content(chunk_size=128):
                file.write(chunk)
        print(f"Image downloaded successfully to {save_path}")
    else:
        print(f"Failed to download image. Status code: {response.status_code}")
    return save_path



def get_embed(url):
    return {"type": "embed", "embed": {"url": url}}


# ------------------------
# Rate limiting and retries
# ------------------------

class RateLimiter:
    """Simple thread-safe sliding-window rate limiter.

    Ensures no more than max_calls occur within period_seconds. If the limit
    would be exceeded, acquire() sleeps until a slot is available (with jitter).
    """

    def __init__(self, max_calls: int, period_seconds: float = 1.0):
        if max_calls <= 0:
            max_calls = 1
        if period_seconds <= 0:
            period_seconds = 1.0
        self.max_calls = int(max_calls)
        self.period_seconds = float(period_seconds)
        self._timestamps = collections.deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                # Drop timestamps outside the window
                while self._timestamps and (now - self._timestamps[0]) > self.period_seconds:
                    self._timestamps.popleft()

                if len(self._timestamps) < self.max_calls:
                    self._timestamps.append(now)
                    return

                earliest = self._timestamps[0]
                wait_seconds = max(0.0, self.period_seconds - (now - earliest))

            # Add 0-25% jitter to spread bursts
            jitter = random.uniform(0.0, 0.25)
            time.sleep(wait_seconds * (1.0 + jitter))


def _extract_status_and_retry_after(exc: Exception):
    status = None
    retry_after_seconds = None
    # Requests exceptions
    response = getattr(exc, "response", None)
    if response is not None:
        try:
            status = getattr(response, "status_code", None)
            headers = getattr(response, "headers", {}) or {}
            if "Retry-After" in headers:
                val = headers.get("Retry-After")
                try:
                    retry_after_seconds = float(val)
                except Exception:
                    # Some servers send HTTP-date; fall back to exponential backoff
                    retry_after_seconds = None
        except Exception:
            pass

    # Notion SDK exceptions often have .status and sometimes .code
    if status is None:
        status = getattr(exc, "status", None)

    # Heuristic: message contains 'rate limit'
    if status is None and isinstance(exc, Exception):
        msg = str(exc).lower()
        if "rate limit" in msg or "too many requests" in msg:
            status = 429

    return status, retry_after_seconds


def retry_with_backoff(
    max_attempts: int = 6,
    base_delay: float = 0.8,
    max_delay: float = 20.0,
    jitter: float = 0.2,
    on_status_codes = None,
    limiter: Optional[RateLimiter] = None,
):
    """Decorator for exponential backoff with jitter and optional rate limiting.

    - Retries on HTTP status codes in on_status_codes (default: 429, 409, 500, 502, 503, 504)
    - Retries on requests-related network errors
    - Honors Retry-After header when present
    - Calls limiter.acquire() before each attempt, if provided
    """

    if on_status_codes is None:
        on_status_codes = {429, 409, 500, 502, 503, 504}
    else:
        on_status_codes = set(on_status_codes)

    def decorator(func):
        def _sleep(attempt, retry_after):
            if retry_after is not None:
                delay = float(retry_after)
            else:
                delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            # multiplicative jitter in [1-jitter, 1+jitter]
            if jitter > 0:
                factor = 1.0 + random.uniform(-jitter, jitter)
                delay = max(0.0, delay * factor)
            time.sleep(delay)

        def wrapper(*args, **kwargs):
            attempt = 0
            while True:
                attempt += 1
                if limiter is not None:
                    limiter.acquire()
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    status, retry_after = _extract_status_and_retry_after(e)
                    is_requests_error = isinstance(e, requests.exceptions.RequestException)
                    should_retry = (status in on_status_codes) or is_requests_error
                    if not should_retry or attempt >= max_attempts:
                        raise
                    _sleep(attempt, retry_after)
        return wrapper
    return decorator


# Global limiters (configurable via env vars)
_notion_qps_env = os.getenv("NOTION_QPS", "3").strip()
_weread_qps_env = os.getenv("WEREAD_QPS", "5").strip()
try:
    _notion_qps = max(1, int(float(_notion_qps_env)))
except Exception:
    _notion_qps = 3
try:
    _weread_qps = max(1, int(float(_weread_qps_env)))
except Exception:
    _weread_qps = 5

NOTION_RATE_LIMITER = RateLimiter(max_calls=_notion_qps, period_seconds=1.0)
WEREAD_RATE_LIMITER = RateLimiter(max_calls=_weread_qps, period_seconds=1.0)
