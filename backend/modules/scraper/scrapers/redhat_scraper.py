from modules.scraper.base.workday_scraper import INDIA_COUNTRY_FACET_ID, WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'redhat.wd5.myworkdayjobs.com'
TENANT = 'redhat'
SITE = 'jobs'
COMPANY_NAME = 'RedHat'
COUNTRY_FACET_PARAMETER = 'a'


@register_scraper
class RedhatScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.REDHAT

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
        return {COUNTRY_FACET_PARAMETER: [INDIA_COUNTRY_FACET_ID], **self.configured_facets}
