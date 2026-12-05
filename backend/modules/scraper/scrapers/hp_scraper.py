from modules.scraper.base.eightfold_scraper import EightfoldScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

HOST = 'apply.hp.com'
COMPANY_NAME = 'HP'
DOMAIN = 'hp.com'


@register_scraper
class HpScraper(EightfoldScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.HP

    @property
    def host(self) -> str:
        return HOST

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def domain(self) -> str:
        return DOMAIN
