import logging
import os
import shutil
import subprocess
import time
from collections.abc import Callable

from common.utils.duration import format_duration

logger = logging.getLogger(__name__)


class NotificationManager:
    """Manages OS notifications using zenity."""

    @staticmethod
    def show(title: str, message: str, width: int | None = None, height: int | None = None) -> None:
        logger.info('Notification: %s - %s', title, message)
        NotificationManager._run(['zenity', '--info', '--title', title, '--text', message], width, height)

    @staticmethod
    def show_table(
        title: str,
        columns: list[str],
        rows: list[list[str]],
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        """Displays a read-only table dialog - one row per entry in `rows`, each a list of
        cell values matching `columns` in order."""
        logger.info('Notification: %s - columns=%s rows=%s', title, columns, rows)
        command = ['zenity', '--list', '--title', title]
        for column in columns:
            command += ['--column', column]
        for row in rows:
            command += [str(cell) for cell in row]
        NotificationManager._run(command, width, height)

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
        NotificationManager.show(f'{label} complete', f'{label} finished successfully in {duration}.')

    @staticmethod
    def _run(command: list[str], width: int | None, height: int | None) -> None:
        if shutil.which('zenity') is None:
            logger.warning('zenity is not installed; skipping the desktop notification.')
            return

        if width is not None:
            command += ['--width', str(width)]
        if height is not None:
            command += ['--height', str(height)]

        # Cron/@reboot processes have no desktop session variables, so zenity can't find the display.
        runtime_dir = f'/run/user/{os.getuid()}'
        env = os.environ.copy()
        env.setdefault('XDG_RUNTIME_DIR', runtime_dir)
        env.setdefault('WAYLAND_DISPLAY', 'wayland-0')
        env.setdefault('DBUS_SESSION_BUS_ADDRESS', f'unix:path={runtime_dir}/bus')

        # Detached and non-blocking: the dialog stays open until dismissed.
        # stdout is discarded because zenity prints the selected table row there; stderr stays logged.
        subprocess.Popen(
            command,
            env=env,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
        )
