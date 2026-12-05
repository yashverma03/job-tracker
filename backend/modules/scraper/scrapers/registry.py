import importlib
import pkgutil
from typing import TypeVar

from common.exceptions.api_exceptions import ApiError
from modules.app_config.services.config_service import SCRAPERS_FILE, get_enabled_scraper_settings, get_scraper_settings
from modules.company.utils import normalize_company_name
from modules.scraper.base.base_scraper import BaseScraper

_PACKAGE_NAME = __name__.rpartition('.')[0]

_registered_scrapers: list[type[BaseScraper]] = []

ScraperT = TypeVar('ScraperT', bound=BaseScraper)


def register_scraper(scraper_cls: type[ScraperT]) -> type[ScraperT]:
    """Class decorator: adding `@register_scraper` above a new BaseScraper subclass is
    the only step needed to wire it into the pipeline - no separate list to update."""
    _registered_scrapers.append(scraper_cls)
    return scraper_cls


def _import_all_scraper_modules() -> None:
    package = importlib.import_module(_PACKAGE_NAME)
    for module_info in pkgutil.iter_modules(package.__path__):
        if module_info.name != 'registry':
            importlib.import_module(f'{_PACKAGE_NAME}.{module_info.name}')


def _settings_errors(scraper: BaseScraper) -> list[str]:
    """Problems with this scraper's scrapers.json entry: invalid `filters`, or (when enabled)
    `company_names` missing the company the scraper stores on its jobs."""
    settings = get_scraper_settings(scraper.name)
    if settings is None:
        return []

    try:
        _ = scraper.filters
    except ApiError as exc:
        return [exc.message]

    company_name = scraper.company_name
    covered_names = {normalize_company_name(name) for name in settings.company_names}
    if settings.enabled and company_name is not None and normalize_company_name(company_name) not in covered_names:
        return [f'{SCRAPERS_FILE}: company_names of scraper "{scraper.name.value}" must include "{company_name}".']
    return []


def get_enabled_scrapers() -> list[BaseScraper]:
    """Every registered scraper marked `enabled` in scrapers.json, in registration order. A
    scraper without an entry there does not run."""
    _import_all_scraper_modules()
    scrapers = [scraper_cls() for scraper_cls in _registered_scrapers]

    errors = [error for scraper in scrapers for error in _settings_errors(scraper)]
    if errors:
        raise ApiError('\n'.join(errors), status_code=500)

    enabled_names = {settings.name for settings in get_enabled_scraper_settings()}
    return [scraper for scraper in scrapers if scraper.name in enabled_names]
