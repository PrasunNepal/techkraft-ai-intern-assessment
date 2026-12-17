"""Clean helpdesk tickets and perform lightweight NLP preprocessing."""
from collections import Counter
from html import unescape
import json
import logging
import re
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
LOGGER = logging.getLogger(__name__)

PROJECT_DIR = Path(__file__).resolve().parent
INPUT_PATH = PROJECT_DIR / "data" / "support_tickets.json"
OUTPUT_PATH = PROJECT_DIR / "data" / "cleaned_tickets.json"

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do",
    "does", "for", "from", "has", "have", "how", "i", "in", "is", "it",
    "its", "me", "my", "of", "on", "or", "our", "the", "their", "to",
    "was", "what", "when", "where", "which", "who", "why", "with",
    "you", "your", "after",
}


def clean_tickets(tickets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the first ticket per ID and discard missing or blank queries."""
    cleaned = []
    seen_ids = set()

    for ticket in tickets:
        ticket_id = ticket.get("ticket_id")
        if not ticket_id or ticket_id in seen_ids:
            continue
        # Mark the ID as seen before validating the query: first occurrence wins.
        seen_ids.add(ticket_id)

        query = ticket.get("query")
        if not isinstance(query, str):
            LOGGER.warning("Skipping %s: query is missing or not text", ticket_id)
            continue

        query = unescape(query)
        query = re.sub(r"<[^>]*>", " ", query)
        query = re.sub(r"\s+", " ", query).strip()
        if not query:
            LOGGER.warning("Skipping %s: query is blank", ticket_id)
            continue

        cleaned.append({**ticket, "query": query})

    return cleaned


def preprocess_text(text: str) -> list[str]:
    """Lowercase, tokenize alphanumeric words, and remove common stop words."""
    normalized = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    tokens = normalized.split()
    return [token for token in tokens if token not in STOP_WORDS]


def analyze_tickets(cleaned_tickets: list[dict[str, Any]]) -> dict[str, Any]:
    """Print summary statistics and save cleaned records with token lists."""
    category_counts = Counter(ticket.get("category", "Unknown") for ticket in cleaned_tickets)
    keyword_counts = Counter()
    enriched_records = []

    for ticket in cleaned_tickets:
        tokens = preprocess_text(ticket["query"])
        keyword_counts.update(tokens)
        enriched_records.append({**ticket, "tokens": tokens})

    summary = {
        "total_valid_tickets": len(cleaned_tickets),
        "category_counts": dict(sorted(category_counts.items())),
        "top_5_keywords": [
            {"keyword": word, "count": count}
            for word, count in keyword_counts.most_common(5)
        ],
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(enriched_records, indent=2), encoding="utf-8")

    print(f"Valid tickets: {summary['total_valid_tickets']}")
    print(f"Tickets per category: {summary['category_counts']}")
    print("Top 5 keywords:")
    for item in summary["top_5_keywords"]:
        print(f"  {item['keyword']}: {item['count']}")
    print(f"Saved cleaned records to: {OUTPUT_PATH}")
    return summary


def main() -> None:
    """Load the source JSON and run the cleaning/analysis pipeline."""
    try:
        tickets = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.error("Could not load ticket data: %s", exc)
        raise SystemExit(1) from exc

    cleaned = clean_tickets(tickets)
    analyze_tickets(cleaned)


if __name__ == "__main__":
    main()
