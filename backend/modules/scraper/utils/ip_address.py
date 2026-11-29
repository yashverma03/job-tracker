import threading

from curl_cffi import requests

# Plain HTTP (no TLS handshake) and a ~15 byte body keep the proxy bandwidth cost of the check minimal.
EXIT_IP_CHECK_URL = 'http://api.ipify.org'
EXIT_IP_CHECK_TIMEOUT_SECONDS = 30
# How many fresh proxy sessions to try for an unused exit IP before settling for the last one.
MAX_UNIQUE_IP_ATTEMPTS = 10

_seen_exit_ips: set[str] = set()
_seen_exit_ips_lock = threading.Lock()


def reset_exit_ips() -> None:
    """Forget the IPs seen so far, so uniqueness is enforced per run rather than per process."""
    with _seen_exit_ips_lock:
        _seen_exit_ips.clear()


def claim_exit_ip(session: requests.Session) -> bool:
    """True if the session's exit IP has not been used before in the current run (and records it),
    or if it can't be determined - an unverifiable IP is not worth blocking a run on."""
    try:
        ip = session.get(EXIT_IP_CHECK_URL, timeout=EXIT_IP_CHECK_TIMEOUT_SECONDS).text.strip()
    except requests.exceptions.RequestException:
        return True
    if not ip:
        return True
    with _seen_exit_ips_lock:
        if ip in _seen_exit_ips:
            return False
        _seen_exit_ips.add(ip)
        return True
