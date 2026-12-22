"""Yeniden kullanilabilir arayuz bilesenleri."""

from __future__ import annotations

from app.ui.components.badges import (
    ocr_confidence_badge_html,
    tag_chip_html,
    tag_chips_html,
    type_badge_html,
)
from app.ui.components.cards import result_card, result_card_html
from app.ui.components.header import page_header, page_header_html
from app.ui.components.states import (
    empty_state,
    empty_state_html,
    privacy_notice,
    privacy_notice_html,
)

__all__ = [
    "empty_state",
    "empty_state_html",
    "ocr_confidence_badge_html",
    "page_header",
    "page_header_html",
    "privacy_notice",
    "privacy_notice_html",
    "result_card",
    "result_card_html",
    "tag_chip_html",
    "tag_chips_html",
    "type_badge_html",
]
