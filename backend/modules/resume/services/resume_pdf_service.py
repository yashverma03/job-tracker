import io
import os
import re
from functools import cache
from xml.sax.saxutils import escape

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from common.exceptions.api_exceptions import ApiError
from modules.app_config.services.config_service import RESUME_CONFIG_FILE, get_resume_config
from modules.app_config.types.config_types import ParagraphStyleSettings, ResumeConfig
from modules.app_config.utils.template_renderer import render_template
from modules.resume.types.resume_types import ResumeContent, ResumeInput

PAGE_SIZES = {'A4': A4, 'LETTER': LETTER}
LINK_REFERENCE_PREFIX = 'links.'

PARAGRAPH_STYLE_ARGUMENTS = {
    'font_name': 'fontName',
    'font_size': 'fontSize',
    'leading': 'leading',
    'alignment': 'alignment',
    'space_before': 'spaceBefore',
    'space_after': 'spaceAfter',
    'left_indent': 'leftIndent',
    'bullet_indent': 'bulletIndent',
    'bullet_font_name': 'bulletFontName',
}


@cache
def _register_fonts() -> None:
    for family, files in get_resume_config().fonts.items():
        pdfmetrics.registerFont(TTFont(family, files.regular))
        bold = f'{family}-Bold' if files.bold else None
        italic = f'{family}-Italic' if files.italic else None
        if bold:
            pdfmetrics.registerFont(TTFont(bold, files.bold))
        if italic:
            pdfmetrics.registerFont(TTFont(italic, files.italic))
        pdfmetrics.registerFontFamily(family, normal=family, bold=bold, italic=italic)


def _paragraph_style(name: str, settings: ParagraphStyleSettings) -> ParagraphStyle:
    kwargs = {
        argument: getattr(settings, field)
        for field, argument in PARAGRAPH_STYLE_ARGUMENTS.items()
        if getattr(settings, field) is not None
    }
    if settings.text_color is not None:
        kwargs['textColor'] = colors.HexColor(settings.text_color)
    return ParagraphStyle(name, **kwargs)


class _ResumeStyles:
    def __init__(self, config: ResumeConfig):
        styles = config.theme.styles
        self.name = _paragraph_style('Name', styles.name)
        self.contact = _paragraph_style('Contact', styles.contact)
        self.heading = _paragraph_style('Heading', styles.heading)
        self.body = _paragraph_style('Body', styles.body)
        self.bullet = _paragraph_style('Bullet', styles.bullet)
        self.role = _paragraph_style('Role', styles.role)
        self.date = _paragraph_style('Date', styles.date)


def _render_bullet(text: str) -> str:
    # Stored bullets mark metrics with **double asterisks**; escape any raw XML-special characters first
    # (Paragraph markup is HTML-like) so the metric markers are the only thing translated into <b> tags.
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', escape(text))


def _two_column_row(left: str, right: str, left_style: ParagraphStyle, right_style: ParagraphStyle, usable_width: float) -> Table:
    table = Table(
        [[Paragraph(left, left_style), Paragraph(right, right_style)]],
        colWidths=[usable_width * 0.7, usable_width * 0.3],
    )
    table.hAlign = 'LEFT'
    table.setStyle(TableStyle([
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    return table


class _ResumeStoryBuilder:
    def __init__(self, config: ResumeConfig, resume_input: ResumeInput, content: ResumeContent, usable_width: float):
        self.config = config
        self.theme = config.theme
        self.styles = _ResumeStyles(config)
        self.resume_input = resume_input
        self.content = content
        self.usable_width = usable_width

    def build(self) -> list:
        contact = self.resume_input.contact
        story = [
            Paragraph(contact.name, self.styles.name),
            Paragraph(self._contact_line(), self.styles.contact),
            Spacer(1, 12),
        ]
        renderers = {
            'summary': self._summary,
            'experience': self._experience,
            'skills': self._skills,
            'certifications': self._certifications,
            'education': self._education,
        }
        for section in self.config.sections:
            if not section.enabled:
                continue
            section_story = renderers[section.type]()
            if section_story:
                story += self._heading(section.heading) + section_story
        return story

    def _link(self, url: str, label: str) -> str:
        return f'<link href="{url}"><font color="{self.theme.link_color}"><u>{label}</u></font></link>'

    def _contact_item(self, reference: str) -> str:
        contact = self.resume_input.contact
        if reference == 'email':
            return contact.email
        if reference == 'phone':
            return contact.phone
        if reference.startswith(LINK_REFERENCE_PREFIX):
            label = reference.removeprefix(LINK_REFERENCE_PREFIX)
            link = next((link for link in contact.links if link.label == label), None)
            return self._link(link.url, link.label) if link and link.url else ''
        raise ApiError(f'{RESUME_CONFIG_FILE}: unknown contact_line entry "{reference}"', status_code=500)

    def _contact_line(self) -> str:
        items = [self._contact_item(reference) for reference in self.config.contact_line]
        return ' | '.join(item for item in items if item)

    def _heading(self, text: str) -> list:
        return [
            Paragraph(text, self.styles.heading),
            HRFlowable(width='100%', thickness=0.75, color=colors.HexColor(self.theme.divider_color), spaceAfter=4),
        ]

    def _bullet(self, text: str) -> Paragraph:
        return Paragraph(text, self.styles.bullet, bulletText=self.theme.bullet_char)

    def _summary(self) -> list:
        return [Paragraph(self.content.summary, self.styles.body)]

    def _experience(self) -> list:
        story = []
        entries = list(zip(self.resume_input.experience, self.content.experience_bullets))
        for i, (entry, bullets) in enumerate(entries):
            title = render_template(
                self.config.row_formats.experience, {'title': entry.title, 'company': entry.company}
            )
            story.append(_two_column_row(title, entry.duration, self.styles.role, self.styles.date, self.usable_width))
            story.append(Spacer(1, 3))
            story += [self._bullet(_render_bullet(bullet)) for bullet in bullets]
            if i < len(entries) - 1:
                story.append(Spacer(1, 14))
        return story

    def _skills(self) -> list:
        return [self._bullet(', '.join(self.content.skills))] if self.content.skills else []

    def _certifications(self) -> list:
        return [self._bullet(self._link(cert.url, cert.label)) for cert in self.resume_input.certifications]

    def _education(self) -> list:
        story = []
        for edu in self.resume_input.education:
            title = render_template(
                self.config.row_formats.education, {'degree': edu.degree, 'institution': edu.institution}
            )
            story.append(_two_column_row(title, edu.years, self.styles.body, self.styles.date, self.usable_width))
        return story


def _page_limit_text(max_pages: int) -> str:
    return 'a single page' if max_pages == 1 else f'{max_pages} pages'


def render_resume_pdf(resume_input: ResumeInput, content: ResumeContent, output_path: str) -> None:
    config = get_resume_config()
    _register_fonts()
    page_size = PAGE_SIZES[config.page.size]
    margin = config.page.margin_inches * inch

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=render_template(config.pdf_title, {'name': resume_input.contact.name}),
        author=resume_input.contact.name,
    )
    # SimpleDocTemplate's default Frame adds 6pt of padding on each side beyond leftMargin/rightMargin;
    # Paragraphs wrap within that inset automatically, so our manual Table widths must match it too.
    usable_width = page_size[0] - margin * 2 - 12

    story = _ResumeStoryBuilder(config, resume_input, content, usable_width).build()
    doc.build(story)

    page_count = len(PdfReader(io.BytesIO(buffer.getvalue())).pages)
    if page_count > config.page.max_pages:
        page_limit = _page_limit_text(config.page.max_pages)
        raise ApiError(
            f'Generated resume would span {page_count} pages; content must fit on {page_limit}.',
            status_code=500,
        )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'wb') as f:
        f.write(buffer.getvalue())
