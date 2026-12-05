from modules.scraper.base.workday_scraper import INDIA_COUNTRY_FACET_ID, WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'walmart.wd504.myworkdayjobs.com'
TENANT = 'walmart'
SITE = 'WalmartExternal'
COMPANY_NAME = 'Walmart'


@register_scraper
class WalmartScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.WALMART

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
