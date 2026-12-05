from modules.scraper.base.workday_scraper import INDIA_COUNTRY_FACET_ID, WorkdayScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

WORKDAY_HOST = 'salesforce.wd12.myworkdayjobs.com'
TENANT = 'salesforce'
SITE = 'External_Career_Site'
COMPANY_NAME = 'Salesforce'
COUNTRY_FACET_PARAMETER = 'CF_-_REC_-_LRV_-_Job_Posting_Anchor_-_Country_from_Job_Posting_Location_Extended'


@register_scraper
class SalesforceScraper(WorkdayScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.SALESFORCE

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
