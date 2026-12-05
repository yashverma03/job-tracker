from modules.app_config.types.config_types import LabeledId, StrictConfigModel
from modules.scraper.base.smart_recruiters_scraper import SmartRecruitersScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

COMPANY_IDENTIFIER = 'PHONEPELIMITED'
COMPANY_NAME = 'PhonePe'

# PhonePe's "Department Name" custom field.
DEPARTMENT_NAME_FIELD_ID = '6a7d92cd2e46562183ed41eb'


class PhonePeFilters(StrictConfigModel):
    department_names: list[LabeledId]


@register_scraper
class PhonePeScraper(SmartRecruitersScraper):
    filters_model = PhonePeFilters

    @property
    def name(self) -> ScraperName:
        return ScraperName.PHONEPE

    @property
    def company_identifier(self) -> str:
        return COMPANY_IDENTIFIER

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def search_params(self) -> dict:
        department_ids = [department.id for department in self.filters.department_names]
        return {f'custom_field.{DEPARTMENT_NAME_FIELD_ID}': department_ids}
