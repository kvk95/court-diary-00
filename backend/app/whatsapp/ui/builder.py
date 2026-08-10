# app/whatsapp/ui/builder.py

from app.whatsapp.models.response import (
    Button,
    ListRow,
    ListSection,
    ResponseType,
    WhatsAppResponse,
)


class UI:

    @staticmethod
    def text(
        text: str,
    ) -> WhatsAppResponse:
        return WhatsAppResponse(
            response_type=ResponseType.TEXT,
            text=text,
        )

    @staticmethod
    def buttons(
        text: str,
        buttons: list[Button],
    ) -> WhatsAppResponse:
        return WhatsAppResponse(
            response_type=ResponseType.BUTTONS,
            text=text,
            buttons=buttons,
        )

    @staticmethod
    def button(
        button_id: str,
        title: str,
    ) -> Button:
        return Button(
            id=button_id,
            title=title,
        )

    @staticmethod
    def row(
        row_id: str,
        title: str,
        description: str | None = None,
    ) -> ListRow:
        return ListRow(
            id=row_id,
            title=title,
            description=description,
        )

    @staticmethod
    def section(
        title: str | None,
        rows: list[ListRow],
    ) -> ListSection:
        return ListSection(
            title=title,
            rows=rows,
        )

    @staticmethod
    def list(
        text: str,
        button_text: str,
        sections: list[ListSection],
    ) -> WhatsAppResponse:
        return WhatsAppResponse(
            response_type=ResponseType.LIST,
            text=text,
            button_text=button_text,
            sections=sections,
        )