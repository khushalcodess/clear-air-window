"""
search_cache.py  (replaces backend/src/search_cache.py)

Changes vs. your version:
  * acquire_rate_limit() now WAITS (up to max_wait_seconds) for its slot instead
    of failing at once. Before, the GPS flow (reverse-geocode, then search a
    moment later) hit "busy" because the second call came inside the 2 s window.
  * slot length 1.2 s (Nominatim policy is 1 request/second)
  * integer arithmetic for DynamoDB (it rejects Python floats)
"""

import os
import json
import time
import hashlib

import boto3
from botocore.exceptions import ClientError


CACHE_TTL_SECONDS = 86400
RATE_LIMIT_MS = 1200


def get_table():
    return boto3.resource("dynamodb").Table(
        os.environ["SEARCH_CACHE_TABLE"]
    )


def cache_key(query):
    normalized = " ".join(
        query.lower().strip().split()
    )

    digest = hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()

    return f"search#{digest}"


def get_cached_results(query):
    result = get_table().get_item(
        Key={"cache_key": cache_key(query)},
        ConsistentRead=True
    )

    item = result.get("Item")

    if not item:
        return None

    if int(item["expires_at"]) <= int(time.time()):
        return None

    return json.loads(item["results"])


def save_cached_results(query, results):
    now = int(time.time())

    get_table().put_item(
        Item={
            "cache_key": cache_key(query),
            "results": json.dumps(results),
            "expires_at": now + CACHE_TTL_SECONDS
        }
    )


def acquire_rate_limit(max_wait_seconds=8):
    """Take the shared Nominatim slot. Returns False only after waiting."""
    deadline = time.monotonic() + max_wait_seconds

    while True:
        now = int(time.time() * 1000)

        try:
            get_table().update_item(
                Key={"cache_key": "rate_limit#nominatim"},
                UpdateExpression="SET next_allowed = :next",
                ConditionExpression=(
                    "attribute_not_exists(next_allowed) "
                    "OR next_allowed <= :now"
                ),
                ExpressionAttributeValues={
                    ":now": now,
                    ":next": now + RATE_LIMIT_MS
                }
            )

            return True

        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                != "ConditionalCheckFailedException"
            ):
                raise

        if time.monotonic() >= deadline:
            return False

        time.sleep(0.3)