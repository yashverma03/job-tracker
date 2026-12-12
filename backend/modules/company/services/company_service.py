import calendar
from functools import cache

from django.utils import timezone

from modules.app_config.services.config_service import get_enabled_scraper_settings
from modules.company.enums.company_type import CompanyType
from modules.company.models import Company
from modules.company.utils import normalize_company_name


DEFAULT_COOLING_PERIOD_MONTHS = 6


def _active_companies_queryset():
    return Company.objects.filter(deleted_at__isnull=True)


def build_company_index() -> dict[str, Company]:
    """Active companies keyed by normalized name and aliases; a name wins over another company's alias."""
    companies = list(_active_companies_queryset())
    index = {normalize_company_name(alias): company for company in companies for alias in company.aliases}
    index.update({normalize_company_name(company.name): company for company in companies})
    index.pop('', None)
    return index


def find_company(name: str | None) -> Company | None:
    normalized_name = normalize_company_name(name)
    if not normalized_name:
        return None
    return build_company_index().get(normalized_name)


def get_known_names(name: str) -> list[str]:
    """`name` plus every name and alias of the company it belongs to."""
    company = find_company(name)
    return [name] if company is None else [name, company.name, *filter(None, company.aliases)]


def _add_months(moment, months: int):
    month_index = moment.month - 1 + months
    year = moment.year + month_index // 12
    month = month_index % 12 + 1
    day = min(moment.day, calendar.monthrange(year, month)[1])
    return moment.replace(year=year, month=month, day=day)


def set_cooling_period(name: str, months: int = DEFAULT_COOLING_PERIOD_MONTHS) -> Company:
    """Starts a cooling period ending `months` from now for the company known by `name`.
    Creates a normal-type company when none exists."""
    cooling_period_end_at = _add_months(timezone.now(), months)

    company_name = name.strip()
    company = find_company(company_name)
    if company is None:
        return Company.objects.create(
            name=company_name,
            type=CompanyType.NORMAL,
            cooling_period_end_at=cooling_period_end_at,
        )

    company.cooling_period_end_at = cooling_period_end_at
    company.save(update_fields=['cooling_period_end_at', 'updated_at'])
    return company


def is_blacklisted(name: str | None) -> bool:
    company = find_company(name)
    return company is not None and company.type == CompanyType.BLACKLIST


def is_top_company(name: str | None) -> bool:
    company = find_company(name)
    return company is not None and company.type == CompanyType.TOP_COMPANY


def is_in_cooling_period(name: str | None) -> bool:
    company = find_company(name)
    return (
        company is not None
        and company.cooling_period_end_at is not None
        and company.cooling_period_end_at > timezone.now()
    )


@cache
def _company_names_by_enabled_scraper() -> dict[str, frozenset[str]]:
    return {
        settings.name.value: frozenset(normalize_company_name(name) for name in settings.company_names)
        for settings in get_enabled_scraper_settings()
    }


def is_covered_by_other_scraper(name: str | None, current_scraper_name: str | None) -> bool:
    """True when `name`, or another name of the same company, is one of the `company_names` of an enabled dedicated scraper
    (scrapers.json), so an aggregator scraper (LinkedIn, Wellfound, ...) picking up the
    same company's listings would just create duplicates. Doesn't apply to the scraper
    currently running - e.g. the Microsoft scraper must still be able to insert
    Microsoft jobs."""
    if not normalize_company_name(name):
        return False
    normalized_names = {normalize_company_name(known_name) for known_name in get_known_names(name)}
    return any(
        scraper_name != current_scraper_name and not normalized_names.isdisjoint(company_names)
        for scraper_name, company_names in _company_names_by_enabled_scraper().items()
    )
