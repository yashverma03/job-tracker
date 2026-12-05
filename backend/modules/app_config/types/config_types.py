from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, JsonValue, RootModel, model_validator

from modules.scraper.enums.scraper_name import ScraperName

Number = int | float


class StrictConfigModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


def _reject_line_breaks(lines: list[str]) -> list[str]:
    for index, line in enumerate(lines):
        if '\n' in line or '\r' in line:
            raise ValueError(f'item {index} contains a line break; put each line in its own array item')
    return lines


# Multi-line text is stored as one array item per line and joined with '\n' when rendered.
TextLines = Annotated[list[str], AfterValidator(_reject_line_breaks)]


def _whole_float_to_int(value: object) -> object:
    return int(value) if isinstance(value, float) and value.is_integer() else value


# An int that also accepts a whole float, e.g. a `{{profile.*}}` placeholder resolved from a float profile field.
WholeNumber = Annotated[int, BeforeValidator(_whole_float_to_int)]


class LabeledId(StrictConfigModel):
    """A site-specific filter ID; only `id` is sent, `label` (null when unknown) is for the reader."""

    id: str
    label: str | None


class JobFilters(StrictConfigModel):
    excluded_title_words: list[str]
    allowed_location_substrings: list[str]


class ScraperSettings(StrictConfigModel):
    name: Annotated[ScraperName, Field(strict=False)]
    enabled: bool
    company_names: list[str]
    filters: dict[str, JsonValue]


class ScrapersConfig(RootModel[list[ScraperSettings]]):
    @model_validator(mode='after')
    def _unique_scraper_names(self) -> 'ScrapersConfig':
        names = [scraper.name for scraper in self.root]
        duplicates = sorted({name.value for name in names if names.count(name) > 1})
        if duplicates:
            raise ValueError(f'scraper names must be unique, duplicated: {", ".join(duplicates)}')
        return self


class ShortReferralMessage(StrictConfigModel):
    max_length: int
    lines: TextLines


class LongReferralMessage(StrictConfigModel):
    company_fallback: str
    lines: TextLines


class EmailMessage(StrictConfigModel):
    subject_single: str
    subject_multiple: str
    apply_sentence_single: str
    apply_sentence_multiple: str
    lines: TextLines


class MessagesConfig(StrictConfigModel):
    short_referral: ShortReferralMessage
    long_referral: LongReferralMessage
    email: EmailMessage


class ResumeLimits(StrictConfigModel):
    summary_min_chars: int
    summary_max_chars: int
    bullet_min_count: int
    bullet_max_count: int
    bullet_min_chars: int
    bullet_max_chars: int
    max_skills: int
    skill_max_chars: int


class ResumePageSettings(StrictConfigModel):
    size: Literal['A4', 'LETTER']
    margin_inches: Number
    max_pages: int


class FontFiles(StrictConfigModel):
    regular: str
    bold: str | None
    italic: str | None


class ParagraphStyleSettings(StrictConfigModel):
    """ReportLab ParagraphStyle values; null leaves ReportLab's default in place."""

    font_name: str
    font_size: Number
    leading: Number | None
    alignment: Literal[0, 1, 2] | None
    space_before: Number | None
    space_after: Number | None
    left_indent: Number | None
    bullet_indent: Number | None
    bullet_font_name: str | None
    text_color: str | None


class ResumeThemeStyles(StrictConfigModel):
    name: ParagraphStyleSettings
    contact: ParagraphStyleSettings
    heading: ParagraphStyleSettings
    body: ParagraphStyleSettings
    bullet: ParagraphStyleSettings
    role: ParagraphStyleSettings
    date: ParagraphStyleSettings


class ResumeTheme(StrictConfigModel):
    styles: ResumeThemeStyles
    link_color: str
    divider_color: str
    bullet_char: str


class ResumeRowFormats(StrictConfigModel):
    experience: str
    education: str


class ResumeSection(StrictConfigModel):
    type: Literal['summary', 'experience', 'skills', 'certifications', 'education']
    heading: str
    enabled: bool


class ResumeConfig(StrictConfigModel):
    limits: ResumeLimits
    min_job_description_length: int
    default_resume_only_domains: list[str]
    file_name_pattern: str
    pdf_title: str
    page: ResumePageSettings
    fonts: dict[str, FontFiles]
    theme: ResumeTheme
    contact_line: list[str]
    row_formats: ResumeRowFormats
    sections: list[ResumeSection]
