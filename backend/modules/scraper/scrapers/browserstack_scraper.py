from modules.scraper.base.workday_scraper import WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'browserstack.wd3.myworkdayjobs.com'
TENANT = 'browserstack'
SITE = 'External'
COMPANY_NAME = 'BrowserStack'


@register_scraper
class BrowserStackScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.BROWSERSTACK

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
