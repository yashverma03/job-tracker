from common.utils.text_normalizer import normalize_text
from modules.app_config.services.config_service import get_job_filters


# Only an exact "India" (no city specified) is in scope, not any location that merely
# contains "India" (e.g. "West Bengal, India"). "NA"/"N/A" is matched the same way -
# exact (the whole, word-tokenized location), never a substring - since as a raw
# substring it falsely matches inside unrelated words (e.g. "Canada", "National").
EXACT_ALLOWED_LOCATIONS: list[str] = [
    'india',
    'na',
]


def _words(text: str) -> list[str]:
    """Lowercase `text` and split it into whole words, treating any run of
    non-alphanumeric characters as a separator - so "US-Remote" becomes
    ["us", "remote"] and "Senior, Engineer" becomes ["senior", "engineer"]."""
    return normalize_text(text, ' ').strip().split(' ')


def _exact_match(text: str, candidate: str) -> bool:
    """True if `text`, with every non-alphanumeric character removed entirely (not
    just split on), equals `candidate` - e.g. "N/A" and "na" both reduce to "na" and
    match each other, since here the punctuation is noise, not a word boundary."""
    return normalize_text(text) == normalize_text(candidate)


def _contains_phrase(words: list[str], phrase: str) -> bool:
    """True if `phrase`'s words appear as a consecutive run inside `words`, in the
    same order. A one-word phrase must match one whole word; a two-word phrase must
    match two adjacent words in that exact order, and so on - never a fragment of a
    longer word (e.g. "lead" won't match inside "leadership") and never out of order
    or with other words in between."""
    phrase_words = _words(phrase)
    phrase_len = len(phrase_words)
    return any(words[start : start + phrase_len] == phrase_words for start in range(len(words) - phrase_len + 1))


def is_title_excluded(title: str | None) -> bool:
    """Excluded if any phrase in the configured `excluded_title_words` is found anywhere
    in the title (e.g. "lead" matches "Tech Lead"; "sde 3" matches "SDE 3 Engineer")."""
    if not title:
        return False

    title_words = _words(title)
    if title_words == ['']:
        return False

    excluded_title_words = get_job_filters().excluded_title_words
    return any(_contains_phrase(title_words, word) for word in excluded_title_words)


def is_location_excluded(location: str | None) -> bool:
    """Allowed (not excluded) in two cases: the location exactly equals one of
    `EXACT_ALLOWED_LOCATIONS` once punctuation is stripped (e.g. just "India", or the
    placeholder "N/A" - but not "India, Remote" or "Indiana"); or any phrase in the
    configured `allowed_location_substrings` is found anywhere in it (e.g. "remote" matches
    "US-Remote"; "bengaluru" matches "Bengaluru, India"). Anything else is excluded."""
    if not location:
        return False

    location_words = _words(location)
    if location_words == ['']:
        return False

    if any(_exact_match(location, allowed) for allowed in EXACT_ALLOWED_LOCATIONS):
        return False

    allowed_location_substrings = get_job_filters().allowed_location_substrings
    return not any(_contains_phrase(location_words, city) for city in allowed_location_substrings)
