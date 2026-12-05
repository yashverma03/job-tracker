from modules.app_config.types.config_types import StrictConfigModel


class NoScraperFilters(StrictConfigModel):
    """Filters model for scrapers without personal search filters: their `filters` entry must be `{}`."""
