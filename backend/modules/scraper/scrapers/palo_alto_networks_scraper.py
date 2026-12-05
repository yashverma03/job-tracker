from modules.scraper.base.radancy_scraper import RadancyScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

HOST = 'jobs.paloaltonetworks.com'
COMPANY_NAME = 'Palo Alto Networks'

SEARCH_PARAMS_PREFIX = {
    'ActiveFacetID': '9376352',
    'Distance': 50,
    'RadiusUnitType': 0,
    'Keywords': '',
    'Location': '',
    'ShowRadius': 'False',
}
SEARCH_PARAMS_SUFFIX = {
    'SearchResultsModuleName': 'Section 29 - Search Results',
    'SearchFiltersModuleName': 'Section 29 - Search Filters',
    'SortCriteria': 0,
    'SortDirection': 0,
    'SearchType': 5,
    'ResultsType': 0,
}


@register_scraper
class PaloAltoNetworksScraper(RadancyScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.PALO_ALTO_NETWORKS

    @property
    def host(self) -> str:
        return HOST

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def search_params(self) -> dict:
        return {**SEARCH_PARAMS_PREFIX, **self._facet_filter_params(), **SEARCH_PARAMS_SUFFIX}
