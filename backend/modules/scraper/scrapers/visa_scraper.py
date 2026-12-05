from modules.scraper.base.workday_scraper import INDIA_COUNTRY_FACET_ID, WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'visa.wd5.myworkdayjobs.com'
TENANT = 'visa'
SITE = 'Visa'
COMPANY_NAME = 'Visa'


@register_scraper
class VisaScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.VISA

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
        return {'locationCountry': [INDIA_COUNTRY_FACET_ID], **self.configured_facets}
