"""
Execute authorized searches with keywords, subreddit filters, sort order, and available time filters.
Handle Reddit's after-pagination token.
OAuth, API rate-limit headers, 10 Query / min limit
Normalize submissions and, through a separate supported operation, collect comments.
Save checkpoints and avoid duplicate record IDs.

"""

"""
reddit_client.py

Reddit post search client for disaster research.

Features:
- Keyword and advanced search queries
- Optional subreddit filtering
- Sort and time filters
- Pagination through search results
- Deduplication
- Incremental JSONL output

Requires authorized Reddit API access.
"""

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import praw
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


class RedditSearchClient:
    def __init__(self):
        required = [
            "REDDIT_CLIENT_ID",
            "REDDIT_CLIENT_SECRET",
            "REDDIT_USER_AGENT",
        ]

        missing = [key for key in required if not os.getenv(key)]
        if missing:
            raise RuntimeError(
                f"Missing environment variables: {missing}"
            )

        self.reddit = praw.Reddit(
            client_id=os.environ["REDDIT_CLIENT_ID"],
            client_secret=os.environ["REDDIT_CLIENT_SECRET"],
            user_agent=os.environ["REDDIT_USER_AGENT"],
        )

    @staticmethod
    def normalize(submission, query):
        return {
            "platform": "reddit",
            "post_id": submission.id,
            "title": submission.title,
            "text": submission.selftext or "",
            "subreddit": str(submission.subreddit),
            "created_at": datetime.fromtimestamp(
                submission.created_utc,
                tz=timezone.utc,
            ).isoformat(),
            "url": f"https://www.reddit.com{submission.permalink}",
            "score": submission.score,
            "num_comments": submission.num_comments,
            "query": query,
        }

    def search(
            self,
            query,
            subreddit=None,
            sort="new",
            time_filter="all",
            limit=500,
            output="data/reddit_posts.jsonl",
    ):
        """
        Search Reddit submissions.

        query:
            Reddit search syntax, e.g.
            'Harvey AND evacuation'
            '"Hurricane Harvey"'
            'Houston AND (flood OR rescue)'

        subreddit:
            Optional subreddit name, e.g. "houston".

        sort:
            relevance, hot, top, new, comments, or rising
            (availability may vary by endpoint/library).

        time_filter:
            all, hour, day, week, month, year.

        limit:
            Maximum results to process, not a guarantee that
            Reddit will return that many results.
        """

        allowed_sorts = {
            "relevance", "hot", "top", "new", "comments"
        }
        allowed_times = {
            "all", "hour", "day", "week", "month", "year"
        }

        if sort not in allowed_sorts:
            raise ValueError(f"Unsupported sort: {sort}")
        if time_filter not in allowed_times:
            raise ValueError(
                f"Unsupported time filter: {time_filter}"
            )
        if limit < 1:
            raise ValueError("limit must be positive")

        target = (
            self.reddit.subreddit(subreddit)
            if subreddit
            else self.reddit.subreddit("all")
        )

        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        seen = set()
        count = 0

        logger.info(
            "Searching query=%r subreddit=%s sort=%s",
            query, subreddit or "all", sort,
                   )

        try:
            results = target.search(
                query,
                sort=sort,
                time_filter=time_filter,
                limit=limit,
            )

            with output_path.open(
                    "a", encoding="utf-8"
            ) as file:
                for submission in results:
                    if submission.id in seen:
                        continue

                    seen.add(submission.id)
                    record = self.normalize(submission, query)

                    file.write(
                        json.dumps(record, ensure_ascii=False)
                        + "\n"
                    )
                    file.flush()
                    count += 1

                    if count % 50 == 0:
                        logger.info(
                            "Collected %d posts", count
                        )

                    # Be conservative with request pacing.
                    time.sleep(0.1)

        except Exception:
            logger.exception("Reddit search failed")
            raise

        logger.info("Finished: %d posts collected", count)
        return count


if __name__ == "__main__":
    client = RedditSearchClient()

    # Example Harvey search.
    client.search(
        query='"Hurricane Harvey" OR "Harvey flooding"',
        subreddit="houston",
        sort="new",
        time_filter="all",
        limit=500,
        output="data/harvey_posts.jsonl",
    )

