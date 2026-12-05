from modules.scraper.base.workday_scraper import WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'expedia.wd108.myworkdayjobs.com'
TENANT = 'expedia'
SITE = 'search'
COMPANY_NAME = 'Expedia'


@register_scraper
class ExpediaScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.EXPEDIA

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
