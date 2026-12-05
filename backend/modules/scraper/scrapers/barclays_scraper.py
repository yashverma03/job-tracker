from modules.scraper.base.workday_scraper import WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'barclays.wd3.myworkdayjobs.com'
TENANT = 'barclays'
SITE = 'External_Career_Site_Barclays'
COMPANY_NAME = 'Barclays'


@register_scraper
class BarclaysScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.BARCLAYS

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
