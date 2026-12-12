import logging
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from common.utils.duration import format_duration

logger = logging.getLogger(__name__)

_POST_ON_CONFIRM_SCRIPT = Path(__file__).with_name('post_on_confirm.py')


class NotificationManager:
    """Manages desktop notifications using zenity; they are skipped on machines without it."""

    @staticmethod
    def show(title: str, message: str, width: int | None = None, height: int | None = None) -> None:
        logger.info('Notification: %s - %s', title, message)
        NotificationManager._run(['zenity', '--info', '--title', title, '--text', message], width, height)

    @staticmethod
    def show_table(
        title: str,
        columns: list[str],
        rows: list[list[str]],
        message: str | None = None,
        width: int | None = None,
        height: int | None = None,
        post_button: tuple[str, str] | None = None,
    ) -> None:
        """Displays a read-only table dialog - one row per entry in `rows`, each a list of
        cell values matching `columns` in order. `post_button` is (label, url): clicking it sends a POST to the url."""
        logger.info('Notification: %s - %s columns=%s rows=%s', title, message, columns, rows)
        command = ['zenity', '--list', '--title', title]
        if message is not None:
            command += ['--text', message]
        for column in columns:
            command += ['--column', column]
        for row in rows:
            command += [str(cell) for cell in row]
        NotificationManager._run(command, width, height, post_button)

    @staticmethod
    def run_with_notification(label: str, action: Callable[[], None]) -> None:
        """Runs `action` and shows a single "<label> complete" notification with the elapsed time,
        or "<label> failed" (re-raising) if it raises."""
        started_at = time.time()
        try:
            action()
        except Exception as error:
            NotificationManager.show(f'{label} failed', str(error))
            raise
        duration = format_duration(time.time() - started_at)
        NotificationManager.show(f'{label} complete', f'Completed in {duration}.')

    @staticmethod
    def _run(
        command: list[str], width: int | None, height: int | None, post_button: tuple[str, str] | None = None
    ) -> None:
        if shutil.which('zenity') is None:
            logger.warning('zenity is not installed; skipping the desktop notification.')
            return

        if width is not None:
            command += ['--width', str(width)]
        if height is not None:
            command += ['--height', str(height)]
        if post_button is not None:
            label, url = post_button
            # Zenity orders these Cancel, OK, extra, so only the OK slot is centered.
            command += ['--ok-label', label, '--extra-button', 'OK']
            command = [sys.executable, '-I', str(_POST_ON_CONFIRM_SCRIPT), url, *command]

        # Detached and non-blocking: the dialog stays open until dismissed.
        # stdout is discarded because zenity prints the selected table row there; stderr stays logged.
        try:
            subprocess.Popen(
                command,
                env=NotificationManager._dialog_env(),
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
            )
        except OSError:
            logger.warning('Could not show the desktop notification.', exc_info=True)

    @staticmethod
    def _dialog_env() -> dict[str, str]:
        env = os.environ.copy()
        # Linux cron/@reboot processes have no desktop session variables, so zenity can't find the display.
        if sys.platform.startswith('linux'):
            runtime_dir = f'/run/user/{os.getuid()}'
            env.setdefault('XDG_RUNTIME_DIR', runtime_dir)
            env.setdefault('WAYLAND_DISPLAY', 'wayland-0')
            env.setdefault('DBUS_SESSION_BUS_ADDRESS', f'unix:path={runtime_dir}/bus')
        return env
