from modules.app_config.services.config_service import get_resume_config
from modules.resume.types.resume_types import ResumeInput

BOLD_MARKER = '**'


def _visible_length(text: str) -> int:
    return len(text.replace(BOLD_MARKER, ''))


def validate_resume_data(
    summary: str, experience_bullets: list[list[str]], skills: list[str], resume_input: ResumeInput
) -> list[str]:
    """Returns every length/count violation at once, so the caller can fix them all in a single retry."""
    limits = get_resume_config().limits
    errors = []

    if not limits.summary_min_chars <= len(summary) <= limits.summary_max_chars:
        errors.append(
            f'summary is {len(summary)} characters; it must be {limits.summary_min_chars}-{limits.summary_max_chars}.'
        )

    entries = resume_input.experience
    if len(experience_bullets) != len(entries):
        errors.append(
            f'experienceBullets has {len(experience_bullets)} entries; it must have exactly {len(entries)} '
            '(one array per experience entry, in the same order).'
        )
    else:
        for index, (entry, bullets) in enumerate(zip(entries, experience_bullets)):
            label = f'experienceBullets[{index}] ({entry.title} at {entry.company})'
            if not limits.bullet_min_count <= len(bullets) <= limits.bullet_max_count:
                errors.append(
                    f'{label} has {len(bullets)} bullets; '
                    f'it must have {limits.bullet_min_count}-{limits.bullet_max_count}.'
                )
            for bullet_index, bullet in enumerate(bullets, start=1):
                length = _visible_length(bullet)
                if not limits.bullet_min_chars <= length <= limits.bullet_max_chars:
                    errors.append(
                        f'{label} bullet {bullet_index} is {length} characters; '
                        f'it must be {limits.bullet_min_chars}-{limits.bullet_max_chars}.'
                    )

    if not 1 <= len(skills) <= limits.max_skills:
        errors.append(f'skills has {len(skills)} entries; it must have 1-{limits.max_skills}.')
    for skill in skills:
        if len(skill) > limits.skill_max_chars:
            errors.append(f'skill "{skill}" is {len(skill)} characters; it must be at most {limits.skill_max_chars}.')

    return errors
