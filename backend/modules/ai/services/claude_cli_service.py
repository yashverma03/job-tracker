import json
import os
import shutil
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path

from common.utils.env import get_env
from modules.ai.utils.ai_log import log_ai_call

CLAUDE_CLI_TIMEOUT_SECONDS = 3 * 60 * 60
CLAUDE_CLI_MODEL_ENV_KEY = 'CLAUDE_CLI_MODEL'
CLAUDE_CLI_CONFIG_DIR_ENV_KEY = 'CLAUDE_CLI_CONFIG_DIR'
CLAUDE_CLI_WORKSPACE_DIR_ENV_KEY = 'CLAUDE_CLI_WORKSPACE_DIR'
CLAUDE_CLI_SESSION_COPY_DIR_ENV_KEY = 'CLAUDE_CLI_SESSION_COPY_DIR'

# The skills only run commands and edit files, so everything else is left out to keep the context small.
CLAUDE_CLI_TOOLS = 'Bash,Read,Write,Edit'
CLAUDE_CLI_SETTINGS = {
    'disableBundledSkills': True,
    'disableClaudeAiConnectors': True,
    'disableWorkflows': True,
    'syncClaudeAiSkills': False,
}

# The worker process (Django-Q) doesn't inherit the interactive shell's PATH, so `claude`
# isn't found by name there even though it resolves fine in a terminal. Fall back to the
# well-known install location used by the native installer if PATH lookup fails.
CLAUDE_CLI_FALLBACK_PATH = os.path.expanduser('~/.local/bin/claude')

# Vars that make the `claude` CLI authenticate against the pay-per-token Anthropic API
# instead of the interactive claude.ai (subscription) login used everywhere else. Stripped
# so this behaves like a normal `claude` run in a terminal rather than billing the API key.
API_KEY_ENV_VARS = (
    'ANTHROPIC_API_KEY',
    'ANTHROPIC_AUTH_TOKEN',
    'ANTHROPIC_BASE_URL',
    'CLAUDE_CODE_USE_BEDROCK',
    'CLAUDE_CODE_USE_VERTEX',
)


def _subprocess_env() -> dict:
    env = {key: value for key, value in os.environ.items() if key not in API_KEY_ENV_VARS}

    env['CLAUDE_CONFIG_DIR'] = get_env(CLAUDE_CLI_CONFIG_DIR_ENV_KEY)
    # The VS Code session history hides runs labelled as CLI/SDK calls.
    env['CLAUDE_CODE_ENTRYPOINT'] = 'claude-vscode'
    env['CLAUDE_CODE_DISABLE_CLAUDE_MDS'] = '1'
    env['CLAUDE_CODE_DISABLE_AUTO_MEMORY'] = '1'
    env['CLAUDE_CODE_DISABLE_BUNDLED_SKILLS'] = '1'
    env['CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS'] = '1'
    env['ENABLE_CLAUDEAI_MCP_SERVERS'] = 'false'

    return env


def _resolve_claude_binary() -> str:
    resolved = shutil.which('claude')
    if resolved:
        return resolved
    if os.path.isfile(CLAUDE_CLI_FALLBACK_PATH):
        return CLAUDE_CLI_FALLBACK_PATH
    raise FileNotFoundError(
        f"'claude' CLI not found on PATH and fallback path does not exist: {CLAUDE_CLI_FALLBACK_PATH}"
    )


def _parse_stream_event(line: str) -> dict:
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return event if isinstance(event, dict) else {}


def _copy_session(session_id: str) -> None:
    copy_dir = os.environ.get(CLAUDE_CLI_SESSION_COPY_DIR_ENV_KEY)
    if not copy_dir:
        return

    source_root = Path(get_env(CLAUDE_CLI_CONFIG_DIR_ENV_KEY)).resolve()
    target_root = Path(copy_dir).resolve()
    if source_root == target_root:
        return

    # A failed copy only affects the session history, so it must not fail the run.
    try:
        for source in source_root.glob(f'projects/*/{session_id}.jsonl'):
            target = target_root / source.relative_to(source_root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            log_ai_call(f'CLI SESSION COPIED to={target}')
    except OSError as error:
        log_ai_call(f'CLI SESSION COPY FAILED session_id={session_id} error={error}')


def run_claude_skill(skill_command: str) -> None:
    session_id = str(uuid.uuid4())
    try:
        _run_claude_process(skill_command, session_id)
    finally:
        _copy_session(session_id)


def _run_claude_process(skill_command: str, session_id: str) -> None:
    log_ai_call(f'CLI REQUEST command={skill_command} session_id={session_id}')
    start = datetime.now()
    deadline = time.monotonic() + CLAUDE_CLI_TIMEOUT_SECONDS

    process = subprocess.Popen(
        [
            _resolve_claude_binary(),
            '-p',
            skill_command,
            '--permission-mode',
            'bypassPermissions',
            '--output-format',
            'stream-json',
            '--verbose',
            '--model',
            get_env(CLAUDE_CLI_MODEL_ENV_KEY),
            '--setting-sources',
            'user',
            '--strict-mcp-config',
            '--tools',
            CLAUDE_CLI_TOOLS,
            '--settings',
            json.dumps(CLAUDE_CLI_SETTINGS),
            '--no-chrome',
            '--session-id',
            session_id,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=get_env(CLAUDE_CLI_WORKSPACE_DIR_ENV_KEY),
        env=_subprocess_env(),
    )

    assert process.stdout is not None

    command_name = skill_command.split()[0].lstrip('/')
    result_event: dict = {}

    try:
        for line in process.stdout:
            log_ai_call(f'CLI STREAM {line.rstrip()}')

            event = _parse_stream_event(line)
            if event.get('type') == 'system' and event.get('subtype') == 'init':
                # A missing command is answered as plain text with exit code 0, so check it up front.
                if command_name not in event.get('slash_commands', []):
                    process.kill()
                    process.wait()
                    log_ai_call(f'CLI ERROR command not available: {skill_command}')
                    raise RuntimeError(f"claude CLI command '{skill_command}' is not available in the configured profile")
            elif event.get('type') == 'result':
                result_event = event

            if time.monotonic() > deadline:
                process.kill()
                raise subprocess.TimeoutExpired(process.args, CLAUDE_CLI_TIMEOUT_SECONDS)

        returncode = process.wait(timeout=max(0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        elapsed = (datetime.now() - start).total_seconds()
        log_ai_call(f'CLI TIMEOUT elapsed={elapsed:.1f}s command={skill_command}')
        raise

    elapsed = (datetime.now() - start).total_seconds()
    log_ai_call(f'CLI RESPONSE elapsed={elapsed:.1f}s returncode={returncode}')

    if returncode != 0:
        raise RuntimeError(f'claude CLI exited with code {returncode}: {result_event.get("result", "")}')

    if not result_event or result_event.get('is_error'):
        log_ai_call(f'CLI ERROR command={skill_command} result={result_event.get("result", "no result event")}')
        raise RuntimeError(f'claude CLI reported an error: {result_event.get("result", "no result event")}')
