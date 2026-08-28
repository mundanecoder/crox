import hashlib
import re
from dataclasses import dataclass


BIT_SIZE = 512
HASH_COUNT = 4
DUPLICATE_SIMILARITY_THRESHOLD = 0.68

_STOP_WORDS = {
    "and",
    "are",
    "been",
    "for",
    "from",
    "have",
    "into",
    "not",
    "the",
    "this",
    "with",
}


@dataclass(frozen=True)
class IssueDuplicateInput:
    title: str
    description: str
    topic: str
    scope: str
    location: str
    latitude: float | None
    longitude: float | None


def build_issue_bloom_filter(value: IssueDuplicateInput) -> str:
    bits = 0
    for token in _issue_tokens(value):
        for index in range(HASH_COUNT):
            digest = hashlib.blake2b(
                f"{token}:{index}".encode("utf-8"),
                digest_size=8,
            ).digest()
            bits |= 1 << (int.from_bytes(digest, "big") % BIT_SIZE)
    return f"{bits:0{BIT_SIZE // 4}x}"


def bloom_similarity(left_filter: str | None, right_filter: str | None) -> float:
    if not left_filter or not right_filter:
        return 0

    left = int(left_filter, 16)
    right = int(right_filter, 16)
    union_count = (left | right).bit_count()
    if union_count == 0:
        return 0
    return (left & right).bit_count() / union_count


def is_possible_duplicate(left_filter: str | None, right_filter: str | None) -> bool:
    return (
        bloom_similarity(left_filter, right_filter)
        >= DUPLICATE_SIMILARITY_THRESHOLD
    )


def _issue_tokens(value: IssueDuplicateInput) -> set[str]:
    text = " ".join(
        [
            value.title,
            value.description,
            value.topic,
            value.scope,
            value.location,
        ]
    )
    tokens = {
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if len(token) >= 3 and token not in _STOP_WORDS
    }

    if value.latitude is not None and value.longitude is not None:
        tokens.add(f"geo:{value.latitude:.2f}:{value.longitude:.2f}")

    return tokens
