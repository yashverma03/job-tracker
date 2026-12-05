from modules.app_config.types.config_types import StrictConfigModel
from modules.scraper.base.brassring_scraper import BrassringScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

HOST = 'jobs.ubs.com'
PARTNER_ID = '25008'
SITE_ID = '5012'
COMPANY_NAME = 'UBS'

CITY_FACET = 'formtext2'
FUNCTION_CATEGORY_FACET = 'formtext21'
EXCLUDED_DESCRIPTION_LABELS = {'about us', 'join us', 'disclaimer / policy statements'}


class UbsFilters(StrictConfigModel):
    cities: list[str]
    function_categories: list[str]


@register_scraper
class UbsScraper(BrassringScraper):
    filters_model = UbsFilters

    @property
    def name(self) -> ScraperName:
        return ScraperName.UBS

    @property
    def host(self) -> str:
        return HOST

    @property
    def partner_id(self) -> str:
        return PARTNER_ID

    @property
    def site_id(self) -> str:
        return SITE_ID

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def facet_filters(self) -> dict[str, list[str]]:
        return {CITY_FACET: self.filters.cities, FUNCTION_CATEGORY_FACET: self.filters.function_categories}

    @property
    def excluded_description_labels(self) -> set[str]:
        return EXCLUDED_DESCRIPTION_LABELS
