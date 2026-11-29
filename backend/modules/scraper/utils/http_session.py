import random

from curl_cffi import requests

# Recent, widely-deployed browser TLS/HTTP2 fingerprints curl_cffi can impersonate. Old builds
# (chrome<=124, edge101, safari<=17, firefox<=135) are rare in real traffic and easy to flag.
# Picking one at random per session makes concurrent sessions look like distinct browsers.
IMPERSONATE_PROFILES = [
    'chrome131', 'chrome133a', 'chrome136', 'chrome142', 'chrome145', 'chrome146',
    'safari184', 'safari260',
    'firefox144', 'firefox147',
]

CHROME_PROFILES = [profile for profile in IMPERSONATE_PROFILES if profile.startswith('chrome')]

COMMON_HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
}


def new_session(proxy_url: str | None = None, profiles: list[str] | None = None) -> requests.Session:
    """Build a fresh HTTP session: a random impersonate profile (TLS/browser fingerprint)
    plus the shared baseline headers. Pass proxy_url to route the session through a proxy;
    omit it for a plain direct-connection session. Pass profiles to restrict the pool (e.g.
    CHROME_PROFILES when the request headers are written to match Chrome)."""
    impersonate_profile = random.choice(profiles or IMPERSONATE_PROFILES)

    session = requests.Session(impersonate=impersonate_profile)
    session.headers.update(COMMON_HEADERS)
    if proxy_url:
        session.proxies = {'http': proxy_url, 'https': proxy_url}
    return session
