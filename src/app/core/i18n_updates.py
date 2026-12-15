"""Texts of the update dialog and update settings (English and Ukrainian)."""

from dataclasses import dataclass
from typing import final


@final
@dataclass(frozen=True, slots=True)
class UpdatesTranslations:
    title_fmt: str
    current_fmt: str
    notes_title: str
    btn_install: str
    btn_later: str
    btn_skip: str
    btn_open_page: str
    btn_cancel: str
    downloading: str
    verifying: str
    installing: str
    manual_portable: str
    manual_unsigned: str
    manual_no_assets: str
    err_download: str
    err_checksum: str
    err_launch: str
    setting_check: str
    btn_check_now: str
    up_to_date: str


EN_UPDATES = UpdatesTranslations(
    title_fmt="Version {version} is available",
    current_fmt="You have version {current}. The update keeps your models, settings and AI runtime.",
    notes_title="What's new",
    btn_install="Install update",
    btn_later="Later",
    btn_skip="Skip this version",
    btn_open_page="Open download page",
    btn_cancel="Cancel",
    downloading="Downloading the update...",
    verifying="Checking the update's signature...",
    installing="Installing. The app will close and start again when the update is done.",
    manual_portable="This is the portable version: download the new version from the release page.",
    manual_unsigned="The update could not be verified as signed by the developer, so it was not installed. "
    "You can download it from the release page.",
    manual_no_assets="This release has no installer that can be installed automatically.",
    err_download="The update could not be downloaded. Try again later.",
    err_checksum="The downloaded update is damaged (checksum mismatch). Nothing was installed.",
    err_launch="The installer could not be started.",
    setting_check="Check for updates at startup",
    btn_check_now="Check now",
    up_to_date="You have the latest version.",
)

UK_UPDATES = UpdatesTranslations(
    title_fmt="Доступна версія {version}",
    current_fmt="У вас версія {current}. Оновлення зберігає моделі, налаштування та AI-середовище.",
    notes_title="Що нового",
    btn_install="Встановити оновлення",
    btn_later="Пізніше",
    btn_skip="Пропустити цю версію",
    btn_open_page="Відкрити сторінку завантаження",
    btn_cancel="Скасувати",
    downloading="Завантаження оновлення...",
    verifying="Перевірка підпису оновлення...",
    installing="Встановлення. Програма закриється і запуститься знову після оновлення.",
    manual_portable="Це портативна версія: завантажте нову версію зі сторінки релізу.",
    manual_unsigned="Не вдалося підтвердити, що оновлення підписане розробником, тому його не встановлено. "
    "Ви можете завантажити його зі сторінки релізу.",
    manual_no_assets="У цьому релізі немає інсталятора для автоматичного встановлення.",
    err_download="Не вдалося завантажити оновлення. Спробуйте пізніше.",
    err_checksum="Завантажене оновлення пошкоджене (не збігається контрольна сума). Нічого не встановлено.",
    err_launch="Не вдалося запустити інсталятор.",
    setting_check="Перевіряти оновлення під час запуску",
    btn_check_now="Перевірити зараз",
    up_to_date="У вас остання версія.",
)
