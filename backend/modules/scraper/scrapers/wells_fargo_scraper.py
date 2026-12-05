from modules.scraper.base.workday_scraper import INDIA_COUNTRY_FACET_ID, WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'wf.wd1.myworkdayjobs.com'
TENANT = 'wf'
SITE = 'WellsFargoJobs'
COMPANY_NAME = 'Wells Fargo'


@register_scraper
class WellsFargoScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.WELLS_FARGO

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
