"""Bornes calendaires des lectures de faits d'origine, sans agrégat ni export M10."""

from datetime import date, datetime, time, timedelta

from django.db.models.functions import TruncDate
from django.utils import timezone

from .payloads import invalid_input


def origin_period(rows, field, start, end):
    """Période inclusive de dates locales ; borne haute exclusive, y compris DST."""
    if type(start) is not date or type(end) is not date or start > end or end == date.max:
        raise invalid_input()
    zone = timezone.get_default_timezone()
    lower = datetime.combine(start, time.min, tzinfo=zone)
    upper = datetime.combine(end + timedelta(days=1), time.min, tzinfo=zone)
    return rows.filter(**{field + "__gte": lower, field + "__lt": upper}).annotate(
        origin_day=TruncDate(field, tzinfo=zone)
    )
