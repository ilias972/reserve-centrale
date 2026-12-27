"""Messages that the application itself writes in the history.

They are stored in French, the source language, then translated for each reader.
What a person typed is always shown as is.
"""

from django.utils.translation import gettext, gettext_noop

CORRECTION_BLOCKED = gettext_noop(
    "Correction refusée : conflit de stock à régulariser, puis opération d’origine à vérifier."
)
IDENTIFIED_GOODS_RECEIVED = gettext_noop(
    "Marchandises identifiées traitées par cette réception ; seules les unités régulières sont entrées en réserve."
)
WRITTEN_BY_THE_APPLICATION = {CORRECTION_BLOCKED, IDENTIFIED_GOODS_RECEIVED}


def displayed(message):
    return gettext(message) if message in WRITTEN_BY_THE_APPLICATION else message
