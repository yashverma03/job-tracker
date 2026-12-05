from abc import abstractmethod

from modules.app_config.types.config_types import StrictConfigModel
from modules.jobs.utils.url_cleaner import clean_job_url
from modules.scraper.base.api_scraper import ApiScraper
from modules.scraper.types import ScraperJobData
from modules.scraper.utils.text_cleaner import clean_text

PAGE_SIZE = 10
DEFAULT_HOST = 'app.eightfold.ai'


class EightfoldFilters(StrictConfigModel):
    departments: list[str]
    job_categories: list[str]
    seniority_levels: list[str]
    extra_filters: dict[str, list[str]]


class EightfoldScraper(ApiScraper):
    """Base for scrapers targeting a company's careers site hosted on Eightfold AI
    (`app.eightfold.ai`) - a shared vendor talent/ATS platform many companies run
    their external careers page on unmodified. Every tenant shares the same
    `/api/pcsx/search` (list) and `/api/pcsx/position_details` (detail) endpoints,
    request/response shape, and pagination (a `start` offset, fixed 10-item page size
    not controllable via a `num`/limit param - verified live), differing only by a
    `domain=` tenant param and this tenant's own department/seniority/location search
    facet values.

    Verified live against the `domain=eightfold.ai` tenant: the list endpoint's
    `data.count` field is the true total-match count (constant across pages, confirmed
    by paging to its boundary), so pagination stops there rather than waiting for an
    empty page. List items only expose a single numeric id (`id` / `displayJobId` /
    `atsJobId` - always identical, confirmed across list and detail responses for
    several jobs), with no separate human-facing requisition/reference id anywhere in
    either payload for that tenant. `displayJobId` is the public reference id (it
    equals `id` on that tenant, but differs on others - e.g. HP, where `id` is the
    routing id in the URL and `displayJobId`/`atsJobId` is the real requisition
    number), so `official_id` is `displayJobId`, left null if absent - never the
    routing id."""

    filters_model = EightfoldFilters

    @property
    @abstractmethod
    def domain(self) -> str:
        """Tenant identifier for this company's Eightfold-hosted careers site, e.g.
        'eightfold.ai' - the `domain=` query param value."""

    @property
    @abstractmethod
    def company_name(self) -> str:
        """Display name to store on the job, e.g. 'Eightfold AI'."""

    @property
    def host(self) -> str:
        """Host serving the tenant's careers site and `/api/pcsx/*` endpoints. Defaults
        to the shared `app.eightfold.ai`; override for tenants on a custom domain
        (e.g. 'apply.hp.com'), which expose the identical API under their own host."""
        return DEFAULT_HOST

    @property
    def location(self) -> str:
        """Free-text `location` param. Return '' to omit it, for tenants that scope
        location through `extra_filters` (e.g. a `country` facet) instead."""
        return 'India'

    @property
    def extra_filters(self) -> dict[str, list[str]]:
        """Any other `filter_<name>` facets a tenant uses (e.g. Morgan Stanley's
        `{'businessarea': [...], 'pcsjoblevel': [...], 'country': [...]}`), as
        `{name: [values]}` - each is sent as a repeated `filter_<name>` param. Empty
        means none."""
        return self.filters.extra_filters

    @property
    def include_remote(self) -> bool:
        return True

    @property
    def departments(self) -> list[str]:
        """`filter_department` facet value(s) - verified live to narrow results
        (e.g. 'Engineering'). Empty means unfiltered."""
        return self.filters.departments

    @property
    def job_categories(self) -> list[str]:
        """`filter_job_category` facet value(s), used by tenants that categorize jobs
        this way instead of `filter_department` (e.g. HP). Empty means unfiltered."""
        return self.filters.job_categories

    @property
    def seniority_levels(self) -> list[str]:
        """`filter_seniority` facet value(s) - verified live via this tenant's own
        `filterDef.smartFilters` options (e.g. '1'=Entry, '2'=Mid/Senior, '4'=VP).
        Set per tenant since the numeric ids aren't guaranteed stable across tenants;
        empty means unfiltered."""
        return self.filters.seniority_levels

    @property
    def page_size(self) -> int:
        return PAGE_SIZE

    @property
    def list_url(self) -> str:
        return f'https://{self.host}/api/pcsx/search'

    @property
    def detail_url(self) -> str:
        return f'https://{self.host}/api/pcsx/position_details'

    def build_list_params(self, start: int) -> dict:
        params = {
            'domain': self.domain,
            'query': '',
            'start': start,
            'sort_by': 'timestamp',
            'filter_include_remote': '1' if self.include_remote else '0',
        }
        if self.location:
            params['location'] = self.location
        if self.departments:
            params['filter_department'] = list(self.departments)
        if self.job_categories:
            params['filter_job_category'] = list(self.job_categories)
        if self.seniority_levels:
            params['filter_seniority'] = list(self.seniority_levels)
        for filter_name, values in self.extra_filters.items():
            params[f'filter_{filter_name}'] = list(values)
        return params

    def parse_list_items(self, response_json: dict) -> list[dict]:
        return response_json.get('data', {}).get('positions', [])

    def extract_total_count(self, response_json: dict) -> int | None:
        return response_json.get('data', {}).get('count')

    def map_item_to_listing(self, item: dict) -> ScraperJobData | None:
        position_id = item.get('id')
        if position_id is None:
            self._record_error(None, f'missing position id: {item}')
            return None
        display_job_id = item.get('displayJobId')

        locations = item.get('locations') or item.get('standardizedLocations') or []

        return ScraperJobData(
            url=clean_job_url(f'https://{self.host}/careers/job/{position_id}'),
            official_id=str(display_job_id) if display_job_id else None,
            title=clean_text(item.get('name')),
            company_name=self.company_name,
            location=clean_text('; '.join(locations)) if locations else None,
            extra={'position_id': position_id},
        )

    def build_detail_params(self, listing: ScraperJobData) -> dict:
        return {'position_id': listing.extra['position_id'], 'domain': self.domain, 'hl': 'en'}

    def parse_detail_fields(self, response_json: dict) -> dict:
        description = response_json.get('data', {}).get('jobDescription')
        return {'description': clean_text(description)}
