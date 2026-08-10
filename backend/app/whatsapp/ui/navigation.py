# app/whatsapp/ui/navigation.py

from app.whatsapp.models.response import Button
from app.whatsapp.ui.builder import UI
from app.whatsapp.ui.ids import (
    NavigationId,
    ConfirmId,
)


class Navigation:

    @staticmethod
    def menu() -> Button:
        return UI.button(
            NavigationId.MENU,
            "🏠 Main Menu",
        )

    @staticmethod
    def back() -> Button:
        return UI.button(
            NavigationId.BACK,
            "⬅️ Back",
        )

    @staticmethod
    def cancel() -> Button:
        return UI.button(
            NavigationId.CANCEL,
            "❌ Cancel",
        )

    @staticmethod
    def back_menu() -> list[Button]:
        return [
            Navigation.back(),
            Navigation.menu(),
        ]

    @staticmethod
    def menu_cancel() -> list[Button]:
        return [
            Navigation.menu(),
            Navigation.cancel(),
        ]

    @staticmethod
    def confirm() -> list[Button]:
        return [
            UI.button(
                ConfirmId.YES,
                "✅ Yes",
            ),
            UI.button(
                ConfirmId.NO,
                "❌ No",
            ),
        ]