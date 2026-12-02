# app/whatsapp/session_store.py
#
# In-memory session store for WhatsApp flows.
#
# ⚠️  PRODUCTION NOTE: This is process-local memory.
#     Sessions reset on every server restart / deploy.
#     Replace with Redis or DB-backed store before going live:
#
#       set()  → await redis.setex(phone, 3600, json.dumps(data))
#       get()  → json.loads(await redis.get(phone) or 'null')
#       clear()→ await redis.delete(phone)
#
#     The interface (get/set/clear) is stable — only this file changes.

from __future__ import annotations

import logging

from app.whatsapp.models.session import WhatsAppSession

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# In-memory session store
#
# IMPORTANT:
# This is process-local memory.
#
# With Gunicorn workers > 1, a user's messages can hit different workers
# and therefore different session dictionaries.
#
# For now we are deliberately using one worker while developing.
# Redis will replace this implementation later without changing the
# WhatsApp flow API.
# ---------------------------------------------------------------------------

_sessions: dict[str, WhatsAppSession] = {}


# ---------------------------------------------------------------------------
# Core operations
# ---------------------------------------------------------------------------

def get(phone: str) -> WhatsAppSession | None:
    """
    Return the active WhatsApp session for a phone number.
    """
    session = _sessions.get(phone)

    logger.debug(
        "SESSION GET phone=%s found=%s",
        phone,
        session is not None,
    )

    return session


def set(
    phone: str,
    session: WhatsAppSession | dict,
) -> None:

    if isinstance(session, dict):
        logger.warning(
            "LEGACY SESSION FORMAT phone=%s",
            phone,
        )

        # Temporary compatibility only.
        #
        # This allows existing flows to continue working while
        # we migrate them one by one.

        known_keys = {"handler", "flow", "step", "data", "search_results"}
        legacy_data = {key: value for key, value in session.items() if key not in known_keys}

        _sessions[phone] = WhatsAppSession(
            handler=session.get("handler") or session.get("flow"),
            step=session.get("step"),
            data=session.get("data", {}),
            search_results=session.get("search_results", []),
            legacy_data=legacy_data,
        )

    else:
        _sessions[phone] = session

    logger.debug(
        "SESSION SET phone=%s handler=%s step=%s",
        phone,
        _sessions[phone].handler,
        _sessions[phone].step,
    )


def clear(phone: str) -> None:
    """
    Remove the session for a phone number.
    """
    removed = _sessions.pop(phone, None)

    logger.debug(
        "SESSION CLEAR phone=%s existed=%s",
        phone,
        removed is not None,
    )


def exists(phone: str) -> bool:
    """
    Check whether a phone currently has an active session.
    """
    return phone in _sessions


# ---------------------------------------------------------------------------
# Search-result helpers
# ---------------------------------------------------------------------------

def set_search_results(
    phone: str,
    results: list[dict],
) -> None:
    """
    Store search results in the user's active session.
    """
    session = get(phone)

    if session is None:
        logger.warning(
            "SESSION SEARCH_RESULTS ignored; no session phone=%s",
            phone,
        )
        return

    session.search_results = results

    logger.debug(
        "SESSION SEARCH_RESULTS phone=%s count=%d",
        phone,
        len(results),
    )


def get_search_results(
    phone: str,
) -> list[dict]:
    """
    Return the current session's search results.
    """
    session = get(phone)

    if session is None:
        return []

    return session.search_results


def pick_search_result(
    phone: str,
    message: str,
) -> dict | None:
    """
    Pick a search result using a 1-based numeric index.

    This helper is retained temporarily for legacy flows.

    New interactive flows should eventually use IDs such as:

        case:019dbd...
    """

    results = get_search_results(phone)

    try:
        index = int(message.strip()) - 1
    except ValueError:
        return None

    if index < 0 or index >= len(results):
        return None

    return results[index]

def set_case_context(
    phone: str,
    case_id: str,
    case_number: str,
) -> None:

    session = get(phone)

    if session is None:
        logger.warning(
            "Cannot set case context; no session phone=%s",
            phone,
        )
        return

    session.context.case_id = case_id
    session.context.case_number = case_number


def clear_case_context(phone: str) -> None:

    session = get(phone)

    if session is None:
        return

    session.context.case_id = None
    session.context.case_number = None