# app\whatsapp\ui\navigation.py
from .response import Button


MENU = Button(
    id="menu",
    title="🏠 Menu"
)

BACK = Button(
    id="back",
    title="⬅ Back"
)

CANCEL = Button(
    id="cancel",
    title="❌ Cancel"
)


def menu_cancel():
    return [MENU, CANCEL]


def back_menu():
    return [BACK, MENU]


def confirm_buttons():
    return [
        Button("yes", "✅ Save"),
        Button("no", "❌ Cancel")
    ]