import re

from modules.app_config.types.config_types import LabeledId, StrictConfigModel
from modules.scraper.base.beesite_scraper import DEFAULT_MATCHED_OBJECT_FIELDS, BeesiteScraper
from modules.scraper.enums.scraper_name import ScraperName
from modules.scraper.scrapers.registry import register_scraper

HOST = 'api-deutschebank.beesite.de'
COMPANY_NAME = 'Deutsche Bank'
JOB_URL_TEMPLATE = 'https://careers.db.com/professionals/search-roles/#/professional/job/{position_id}'

INDIA_COUNTRY_CODE = '81'

MATCHED_OBJECT_DESCRIPTOR_FIELDS = (*DEFAULT_MATCHED_OBJECT_FIELDS, 'ApplyURI')
REQUISITION_ID_PATTERN = re.compile(r'_([A-Z]\d{6,})(?:-\d+)?/apply')


class DeutscheBankFilters(StrictConfigModel):
    profession_category_codes: list[LabeledId]
    profession_codes: list[LabeledId]


@register_scraper
class DeutscheBankScraper(BeesiteScraper):
    filters_model = DeutscheBankFilters

    @property
    def name(self) -> ScraperName:
        return ScraperName.DEUTSCHE_BANK

    @property
    def host(self) -> str:
        return HOST

    @property
    def company_name(self) -> str:
        return COMPANY_NAME

    @property
    def job_url_template(self) -> str:
        return JOB_URL_TEMPLATE

    @property
    def search_criteria(self) -> list[dict]:
        profession_category_codes = [code.id for code in self.filters.profession_category_codes]
        profession_codes = [code.id for code in self.filters.profession_codes]
        return [
            {'CriterionName': 'PositionLocation.Country', 'CriterionValue': [INDIA_COUNTRY_CODE]},
            {'CriterionName': 'ProfessionCategory.Code', 'CriterionValue': profession_category_codes},
            {'CriterionName': 'Profession.Code', 'CriterionValue': profession_codes},
        ]

    @property
    def matched_object_descriptor_fields(self) -> tuple[str, ...]:
        return MATCHED_OBJECT_DESCRIPTOR_FIELDS

    def _resolve_official_id(self, descriptor: dict, position_id: str) -> str | None:
        for apply_uri in descriptor.get('ApplyURI') or []:
            match = REQUISITION_ID_PATTERN.search(apply_uri)
            if match:
                return match.group(1)
        self._record_error(None, f'missing requisition id in ApplyURI, official_id will be null: {position_id}')
        return None
