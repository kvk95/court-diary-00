from fastapi import Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.chamber_resolver import resolve_user_chamber
from app.database.models.base.session import get_session
from app.database.models.refm_modules import RefmModulesEnum
from app.database.repositories.users_repository import UsersRepository
from app.services.users_service import UsersService
from app.core.context import set_request_context
from app.validators import ValidationErrorDetail, ErrorCodes


async def get_current_user_webhook(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    # ✅ Parse JSON
    try:
        payload = await request.json()
        request.state.payload = payload
    except Exception:
        raise ValidationErrorDetail(code=ErrorCodes.PERMISSION_DENIED, message="Invalid webhook payload")

    # 🔍 Extract phone
    phone = None
    try:
        entry = payload.get("entry", [])
        if entry:
            change = entry[0].get("changes", [{}])[0]
            messages = change.get("value", {}).get("messages", [])
            if messages:
                phone = messages[0].get("from")
    except Exception:
        pass

    if not phone or not isinstance(phone, str) or not phone.strip():
        raise ValidationErrorDetail(code=ErrorCodes.NOT_FOUND, message="Phone not provided")

    # 🧹 Clean raw input
    raw = phone.replace("whatsapp:", "").strip().lstrip("+")

    # 🔎 Generate DB variants to handle mixed formats (+91... or 10-digit)
    variants = []
    if raw.startswith("91") and len(raw) == 12:
        variants = [f"+{raw}", raw, raw[2:]]  # +91..., 91..., 10-digit
    elif len(raw) == 10:
        variants = [f"+91{raw}", raw]         # +91..., 10-digit
    else:
        variants = [raw]

    #  Lookup user (tries exact matches first)
    user = None
    for p in variants:
        user = await UsersRepository().get_by_phone(session=session, phone=p)
        if user:
            break

    # 🔄 Fallback: legacy 10-digit match (matches your old normalize_phone behavior)
    if not user:
        user = await UsersRepository().get_by_phone(session=session, phone=raw[-10:])

    if not user:
        raise ValidationErrorDetail(code=ErrorCodes.NOT_FOUND, message="User not found")

    # 🔥 resolve chamber (REUSE SAME LOGIC)
    chamber_id = await resolve_user_chamber(
        session=session,
        user_id=user.user_id,
    )

    # 🔥 load full user details
    user_service = UsersService(session=session, module_code=RefmModulesEnum.USER_MANAGEMENT)
    user_details = await user_service.get_user_full_details(
        user_id=user.user_id,
        chamber_id=chamber_id,
    )

    # 🔥 SET CONTEXT (CRITICAL)
    set_request_context(
        user_id=user.user_id,
        chamber_id=chamber_id,
        user_details=user_details,
    )

    return user_details