from modules.app_config.types.config_types import StrictConfigModel
from modules.scraper.base.happydance_scraper import HappydanceScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

HOST = 'jobs.sap.com'
COMPANY_NAME = 'SAP'


class SapFilters(StrictConfigModel):
    teams: list[str]


@register_scraper
class SAPScraper(HappydanceScraper):
    filters_model = SapFilters

    @property
    def name(self) -> ScraperName:
        return ScraperName.SAP

    @property
    def host(self) -> str:
        return HOST

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def search_params(self) -> dict:
        return {'team': self.filters.teams, 'country': ['India']}
