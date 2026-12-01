from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from curl_cffi.requests.exceptions import HTTPError, RequestException
from tenacity import RetryError, retry, retry_if_exception_type, retry_if_result, stop_after_attempt, wait_exponential

# Rate-limit / anti-bot / auth-wall / timeout responses. These are usually a block on the current
# IP or session rather than a real "no", and often clear on a later attempt or a fresh IP.
# Every 5xx is also retried, see _is_retryable_response.
RETRYABLE_STATUS_CODES = {401, 403, 407, 408, 425, 429, 999}
MAX_RETRIES = 5

# Blocks don't clear in a few seconds, so back off 1, 2, 4, 8 minutes between attempts (capped).
RETRY_WAIT_MULTIPLIER_SECONDS = 60
RETRY_MIN_WAIT_SECONDS = 60
RETRY_MAX_WAIT_SECONDS = 480
# A server-provided Retry-After is honored up to this cap so a huge value can't stall a run.
RETRY_AFTER_MAX_SECONDS = 600
_BACKOFF_WAIT = wait_exponential(
    multiplier=RETRY_WAIT_MULTIPLIER_SECONDS, min=RETRY_MIN_WAIT_SECONDS, max=RETRY_MAX_WAIT_SECONDS
)

# Kept short so a large HTML error/challenge page doesn't blow up the log line.
RETRY_ERROR_BODY_LIMIT = 500

_STATUS_HINTS = {
    401: 'unauthorized / unauthenticated',
    403: 'forbidden (likely blocked)',
    407: 'proxy authentication required',
    408: 'request timeout',
    425: 'too early',
    429: 'rate limited (too many requests)',
    999: 'blocked by anti-bot protection',
}


# Response headers that explain a rate limit or block; logged with the error when present.
_DIAGNOSTIC_HEADER_NAMES = ('retry-after', 'cf-mitigated', 'cf-ray', 'server', 'via', 'x-li-pop', 'x-li-uuid')
_DIAGNOSTIC_HEADER_PREFIXES = ('ratelimit', 'x-ratelimit', 'x-rate-limit')


def format_diagnostic_headers(response) -> str:
    """The rate-limit/block related response headers as 'name=value' pairs (Retry-After,
    RateLimit-*, X-RateLimit-*, Cloudflare ids, ...), or '' when none are present."""
    if response is None:
        return ''
    pairs = [
        f'{name}={value}'
        for name, value in response.headers.items()
        if name.lower() in _DIAGNOSTIC_HEADER_NAMES or name.lower().startswith(_DIAGNOSTIC_HEADER_PREFIXES)
    ]
    return ', '.join(pairs)


class RetryExhaustedError(HTTPError):
    """An HTTPError whose message already includes the status and response body."""


def _retry_exhausted_error(method: str, url: str, exc: RetryError, attempts: int) -> RetryExhaustedError:
    """tenacity raises a bare `RetryError` when the last attempt still returned a
    retryable *response* (reraise only applies to exceptions), which says nothing about
    what went wrong. Re-raise it as an `HTTPError` carrying the last response, so
    callers' existing HTTPError handling reports the status and body."""
    response = exc.last_attempt.result()
    status_code = response.status_code
    hint = _STATUS_HINTS.get(status_code, 'server error' if status_code >= 500 else 'retryable status')
    body = (response.text or '')[:RETRY_ERROR_BODY_LIMIT]
    headers = format_diagnostic_headers(response)
    message = (
        f'{method} {url} failed after {attempts} attempts: HTTP {status_code} ({hint}); '
        f'response headers: {headers or "none of note"}; last response body={body!r}'
    )
    return RetryExhaustedError(message, response=response)


def parse_retry_after(response) -> float | None:
    """Seconds to wait per the response's Retry-After header (delta-seconds or HTTP date),
    or None when absent/unparseable."""
    value = (response.headers.get('Retry-After') or '').strip() if response is not None else ''
    if not value:
        return None
    if value.isdigit():
        return min(float(value), RETRY_AFTER_MAX_SECONDS)
    try:
        retry_at = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=timezone.utc)
    return min(max((retry_at - datetime.now(timezone.utc)).total_seconds(), 0.0), RETRY_AFTER_MAX_SECONDS)


def _retry_wait(retry_state) -> float:
    """Exponential backoff, raised to the server's Retry-After when the last attempt returned one."""
    backoff = _BACKOFF_WAIT(retry_state)
    outcome = retry_state.outcome
    if outcome is None or outcome.failed:
        return backoff
    retry_after = parse_retry_after(outcome.result())
    return max(backoff, retry_after) if retry_after is not None else backoff


def _is_retryable_response(response) -> bool:
    return response.status_code in RETRYABLE_STATUS_CODES or response.status_code >= 500


def _request_with_retry(method, get_session, url, on_retry, max_retries, wait, **kwargs):
    attempts = (MAX_RETRIES if max_retries is None else max_retries) + 1

    @retry(
        retry=(retry_if_result(_is_retryable_response) | retry_if_exception_type(RequestException)),
        stop=stop_after_attempt(attempts),
        wait=wait or _retry_wait,
        before_sleep=(lambda *_: on_retry()) if on_retry is not None else None,
        reraise=True,
    )
    def _do_request():
        return getattr(get_session(), method)(url, **kwargs)

    try:
        return _do_request()
    except RetryError as exc:
        raise _retry_exhausted_error(method.upper(), url, exc, attempts) from exc


def get_with_retry(get_session, url, on_retry=None, max_retries=None, wait=None, **kwargs):
    """GET via a session, retrying on 401/403/407/408/425/429/999/5xx responses and any request exception (connection
    errors, SSL errors, timeouts, etc. - curl_cffi raises all of these as subclasses of
    RequestException). `on_retry` runs before each retry's wait (e.g. to swap the session/IP);
    `max_retries` and `wait` (a tenacity wait callable) override the defaults for callers whose
    retries change the IP and so don't need the long backoff."""
    return _request_with_retry('get', get_session, url, on_retry, max_retries, wait, **kwargs)


def post_with_retry(get_session, url, on_retry=None, max_retries=None, wait=None, **kwargs):
    """Same retry behavior as `get_with_retry`, for APIs (e.g. Workday) whose list
    endpoint only accepts POST with a JSON body."""
    return _request_with_retry('post', get_session, url, on_retry, max_retries, wait, **kwargs)
