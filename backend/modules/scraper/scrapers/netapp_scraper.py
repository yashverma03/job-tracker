from modules.scraper.base.radancy_scraper import RadancyScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

SEARCH_PARAMS_PREFIX = {
    'ActiveFacetID': '8604160',
    'Distance': 50,
    'RadiusUnitType': 0,
    'Keywords': '',
    'Location': 'India',
    'ShowRadius': 'False',
}
SEARCH_PARAMS_SUFFIX = {
    'SearchResultsModuleName': 'Search Results',
    'SearchFiltersModuleName': 'Search Filters',
    'SortCriteria': 2,
    'SortDirection': 0,
    'SearchType': 6,
    'OrganizationIds': '27600',
    'ResultsType': 0,
}


@register_scraper
class NetappScraper(RadancyScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.NETAPP

    @property
    def host(self) -> str:
        return 'careers.netapp.com'

    @property
    def company_name(self) -> str:
        return 'NetApp'

    @property
    def search_params(self) -> dict:
        return {**SEARCH_PARAMS_PREFIX, **self._facet_filter_params(include_field_name=False), **SEARCH_PARAMS_SUFFIX}
