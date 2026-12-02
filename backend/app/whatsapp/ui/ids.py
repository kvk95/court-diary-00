# app/whatsapp/ui/ids.py

class MenuId:
    CASES = "menu:cases"
    HEARINGS = "menu:hearings"
    NOTES = "menu:notes"
    REPORTS = "menu:reports"
    UTILITIES = "menu:utilities"


class CaseId:
    ADD = "case:add"
    SEARCH = "case:search"
    LIST = "case:list"
    UPDATE_STATUS = "case:update_status"


class HearingId:
    ADD = "hearing:add"
    TODAY = "hearing:today"
    MONTH = "hearing:month"
    UPCOMING = "hearing:upcoming"


class NoteId:
    ADD = "note:add"


class DashboardId:
    HOME = "dashboard:home"


class NavigationId:
    MENU = "nav:menu"
    BACK = "nav:back"
    CANCEL = "nav:cancel"
    HELP = "nav:help"


class ConfirmId:
    YES = "confirm:yes"
    NO = "confirm:no"


class CaseActionId:
    VIEW = "case_action:view"
    NOTE = "case_action:note"
    HEARING = "case_action:hearing"
    UPDATE_STATUS = "case_action:update_status"
    DOCUMENTS = "case_action:documents"
    HISTORY = "case_action:history"

class CaseSearchId:
    RESULT_PREFIX = "case_search:result:"