from modules.scraper.base.workday_scraper import WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'mastercard.wd1.myworkdayjobs.com'
TENANT = 'mastercard'
SITE = 'CorporateCareers'
COMPANY_NAME = 'Mastercard'


@register_scraper
class MastercardScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.MASTERCARD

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
