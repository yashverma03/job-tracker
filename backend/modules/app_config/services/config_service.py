import json
from functools import cache
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, JsonValue, ValidationError
from pydantic_core import ErrorDetails

from common.exceptions.api_exceptions import ApiError
from modules.app_config.types.config_types import (
    JobFilters,
    MessagesConfig,
    ResumeConfig,
    ScraperSettings,
    ScrapersConfig,
)
from modules.app_config.utils.template_renderer import resolve_placeholder_value
from modules.resume.types.resume_types import ResumeInput
from modules.scraper.enums.scraper_name import ScraperName

DATA_DIR = Path(__file__).resolve().parents[4] / 'data'

RESUME_INPUT_FILE = 'resume-input.json'
SCRAPERS_FILE = 'scrapers.json'
JOB_FILTERS_FILE = 'job-filters.json'
MESSAGES_FILE = 'messages.json'
RESUME_CONFIG_FILE = 'resume-config.json'

PROFILE_PLACEHOLDER_PREFIX = 'profile.'

ModelT = TypeVar('ModelT', bound=BaseModel)


def _error_location(error: ErrorDetails) -> str:
    return '.'.join(str(part) for part in error['loc']) or 'root'


def format_validation_errors(exc: ValidationError) -> str:
    return '\n'.join(f'- {_error_location(error)}: {error["msg"]}' for error in exc.errors())


def _read_json(file_name: str) -> JsonValue:
    path = DATA_DIR / file_name
    if not path.exists():
        example_name = file_name.removesuffix('.json') + '.example.json'
        raise ApiError(f'{file_name} is missing. Copy {example_name} to {file_name} and fill it in.', status_code=500)

    with path.open(encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as exc:
            raise ApiError(f'{file_name} is not valid JSON: {exc}', status_code=500) from exc


def _validate(file_name: str, model: type[ModelT], raw: JsonValue) -> ModelT:
    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        message = f'{file_name} failed schema validation:\n{format_validation_errors(exc)}'
        raise ApiError(message, status_code=500) from exc


def get_resume_input() -> ResumeInput:
    """Read on every call (not cached), so profile edits apply without a restart."""
    return _validate(RESUME_INPUT_FILE, ResumeInput, _read_json(RESUME_INPUT_FILE))


def _profile_placeholder_values(resume_input: ResumeInput) -> dict[str, object]:
    values = {}
    for field_name in ResumeInput.model_fields:
        value = getattr(resume_input, field_name)
        if isinstance(value, (str, int, float)):
            values[f'{PROFILE_PLACEHOLDER_PREFIX}{field_name}'] = value
    return values


def _resolve_placeholders(raw: JsonValue, values: dict[str, object]) -> JsonValue:
    if isinstance(raw, dict):
        return {key: _resolve_placeholders(value, values) for key, value in raw.items()}
    if isinstance(raw, list):
        return [_resolve_placeholders(item, values) for item in raw]
    if isinstance(raw, str):
        return resolve_placeholder_value(raw, values)
    return raw


@cache
def get_scrapers_config() -> ScrapersConfig:
    raw = _read_json(SCRAPERS_FILE)
    try:
        resolved = _resolve_placeholders(raw, _profile_placeholder_values(get_resume_input()))
    except ApiError as exc:
        raise ApiError(f'{SCRAPERS_FILE}: {exc.message}', status_code=500) from exc
    return _validate(SCRAPERS_FILE, ScrapersConfig, resolved)


@cache
def get_job_filters() -> JobFilters:
    return _validate(JOB_FILTERS_FILE, JobFilters, _read_json(JOB_FILTERS_FILE))


@cache
def get_messages_config() -> MessagesConfig:
    return _validate(MESSAGES_FILE, MessagesConfig, _read_json(MESSAGES_FILE))


@cache
def get_resume_config() -> ResumeConfig:
    return _validate(RESUME_CONFIG_FILE, ResumeConfig, _read_json(RESUME_CONFIG_FILE))


def get_client_config() -> dict:
    """The non-secret profile values and message templates the frontend needs."""
    resume_input = get_resume_input()
    return {
        'contact': resume_input.contact.model_dump(),
        'skills_summary': resume_input.skills_summary,
        'messages': get_messages_config().model_dump(),
    }


def get_scraper_settings(name: ScraperName) -> ScraperSettings | None:
    return next((scraper for scraper in get_scrapers_config().root if scraper.name == name), None)


def get_enabled_scraper_settings() -> list[ScraperSettings]:
    return [scraper for scraper in get_scrapers_config().root if scraper.enabled]
