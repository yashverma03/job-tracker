from modules.scraper.base.radancy_scraper import RadancyScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

SEARCH_PARAMS_PREFIX = {
    'ActiveFacetID': '1269750',
    'Distance': 5000,
    'RadiusUnitType': 0,
    'Keywords': '',
    'Location': '',
    'ShowRadius': 'False',
    'CustomFacetName': '',
    'FacetTerm': '',
    'FacetType': 0,
}
SEARCH_PARAMS_SUFFIX = {
    'SearchResultsModuleName': 'Search Results',
    'SearchFiltersModuleName': 'Search Filters',
    'SortCriteria': 0,
    'SortDirection': 0,
    'SearchType': 5,
    'PostalCode': '',
    'ResultsType': 0,
}


@register_scraper
class IntuitScraper(RadancyScraper):
    @property
    def name(self) -> ScraperName:
        return ScraperName.INTUIT

    @property
    def host(self) -> str:
        return 'jobs.intuit.com'

    @property
    def company_name(self) -> str:
        return 'Intuit'

    @property
    def search_params(self) -> dict:
        return {**SEARCH_PARAMS_PREFIX, **self._facet_filter_params(), **SEARCH_PARAMS_SUFFIX}
