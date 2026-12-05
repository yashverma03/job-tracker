import re
from collections.abc import Mapping

from common.exceptions.api_exceptions import ApiError

PLACEHOLDER_PATTERN = re.compile(r'\{\{([^{}]+)\}\}')


def _placeholder_value(key: str, values: Mapping[str, object], template: str) -> object:
    if key not in values:
        raise ApiError(f'Unknown placeholder {{{{{key}}}}} in "{template}"', status_code=500)
    return values[key]


def render_template(template: str, values: Mapping[str, object]) -> str:
    """Replaces every `{{name}}` in `template` with `values[name]`, inserted literally."""
    return PLACEHOLDER_PATTERN.sub(lambda match: str(_placeholder_value(match.group(1), values, template)), template)


def resolve_placeholder_value(value: str, values: Mapping[str, object]) -> object:
    """Like `render_template`, but a value that is exactly one placeholder keeps the source value's type."""
    match = PLACEHOLDER_PATTERN.fullmatch(value)
    if match:
        return _placeholder_value(match.group(1), values, value)
    return render_template(value, values)
