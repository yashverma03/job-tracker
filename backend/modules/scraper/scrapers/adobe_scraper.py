from modules.scraper.base.workday_scraper import INDIA_COUNTRY_FACET_ID, WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'adobe.wd5.myworkdayjobs.com'
TENANT = 'adobe'
SITE = 'external_experienced'
COMPANY_NAME = 'Adobe'


@register_scraper
class AdobeScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.ADOBE

    @property
    def workday_host(self) -> str:
        return WORKDAY_HOST

    @property
    def tenant(self) -> str:
        return TENANT

    @property
    def site(self) -> str:
        return SITE

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def applied_facets(self) -> dict:
        return {**self.configured_facets, 'locationCountry': [INDIA_COUNTRY_FACET_ID]}
