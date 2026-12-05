from modules.scraper.base.workday_scraper import WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'cisco.wd5.myworkdayjobs.com'
TENANT = 'cisco'
SITE = 'Cisco_Careers'
COMPANY_NAME = 'Cisco'


@register_scraper
class CiscoScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.CISCO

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
