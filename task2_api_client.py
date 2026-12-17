"""Fetch sample documents from JSONPlaceholder with a safe fallback."""
import logging
from typing import Any

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
LOGGER = logging.getLogger(__name__)

API_URL = "https://jsonplaceholder.typicode.com/posts"
TIMEOUT_SECONDS = 10

FALLBACK_DOCUMENTS = [
    {
        "doc_id": "fallback-1",
        "title": "VPN password reset guide",
        "content": "Contact the IT helpdesk to reset your VPN password.",
        "word_count": 11,
    },
    {
        "doc_id": "fallback-2",
        "title": "Remote work policy",
        "content": "Employees should consult the HR handbook for remote work guidance.",
        "word_count": 10,
    },
]


def fetch_documents(url: str = API_URL) -> list[dict[str, Any]]:
    """Fetch and transform the first five posts, or return mock documents."""
    LOGGER.info("Starting GET request: %s", url)

    try:
        response = requests.get(url, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        posts = response.json()

        if not isinstance(posts, list):
            raise ValueError("API response must be a JSON list")

        documents = []
        for post in posts[:5]:
            raw_title = post["title"]
            body = post["body"]
            if not isinstance(raw_title, str) or not isinstance(body, str):
                raise ValueError("Post title and body must be strings")
            title = raw_title.strip()

            content = body.replace("\n", " ").strip()
            documents.append(
                {
                    "doc_id": post["id"],
                    "title": title,
                    "content": content,
                    "word_count": len(body.split()),
                }
            )

        LOGGER.info("Request succeeded; transformed %d documents", len(documents))
        return documents

    except requests.exceptions.Timeout:
        LOGGER.exception("API request timed out")
    except requests.exceptions.ConnectionError:
        LOGGER.exception("Could not connect to the API")
    except requests.exceptions.HTTPError:
        LOGGER.exception("API returned an unsuccessful HTTP status")
    except (requests.exceptions.RequestException, ValueError, KeyError, TypeError) as exc:
        LOGGER.error("API response could not be processed: %s", exc)

    LOGGER.warning("Using %d fallback documents", len(FALLBACK_DOCUMENTS))
    return [document.copy() for document in FALLBACK_DOCUMENTS]


def main() -> None:
    documents = fetch_documents()
    for document in documents:
        print(document)


if __name__ == "__main__":
    main()
