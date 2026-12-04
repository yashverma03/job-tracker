def format_duration(seconds: float) -> str:
    """Formats seconds rounded to the nearest minute, e.g. '1 hr 2 min'; under a minute as e.g. '45 sec'."""
    total_seconds = int(max(0.0, seconds) + 0.5)
    if total_seconds < 60:
        return f'{total_seconds} sec'
    total_minutes = int(total_seconds / 60 + 0.5)
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f'{hours} hr {minutes} min'
    if hours:
        return f'{hours} hr'
    return f'{minutes} min'
