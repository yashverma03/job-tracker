from modules.app_config.types.config_types import LabeledId, StrictConfigModel
from modules.scraper.base.avature_scraper import AvatureScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper


class BloombergFilters(StrictConfigModel):
    locations: list[LabeledId]
    experience_levels: list[LabeledId]
    business_areas: list[LabeledId]


def _id_list(values: list[LabeledId]) -> str:
    return f'[{",".join(value.id for value in values)}]'


@register_scraper
class BloombergScraper(AvatureScraper):
    filters_model = BloombergFilters

    @property
    def name(self) -> ScraperName:
        return ScraperName.BLOOMBERG

    @property
    def host(self) -> str:
        return 'bloomberg.avature.net'

    @property
    def company_name(self) -> str:
        return 'Bloomberg'

    @property
    def search_params(self) -> dict:
        filters = self.filters
        return {
            '1845': _id_list(filters.locations),
            '1845_format': 3996,  # filter widget type, always sent alongside its field
            '1686': _id_list(filters.experience_levels),
            '1686_format': 2312,
            '2562': _id_list(filters.business_areas),
            '2562_format': 6594,
            'listFilterMode': 1,  # apply the filters above (1 = filtered search)
        }
