"""Shows a dialog and sends a POST request if it is confirmed (exit code 0).

Run as a detached process, so the caller never waits for the dialog."""

import subprocess
import sys
from urllib import request

REQUEST_TIMEOUT_SECONDS = 30


def main(url: str, dialog_command: list[str]) -> None:
    if subprocess.run(dialog_command, stdout=subprocess.DEVNULL, check=False).returncode != 0:
        return
    try:
        request.urlopen(request.Request(url, method='POST'), timeout=REQUEST_TIMEOUT_SECONDS).close()
    except OSError:
        error_text = 'Request failed. Is the backend running?'
        subprocess.run([dialog_command[0], '--error', '--text', error_text], check=False)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
