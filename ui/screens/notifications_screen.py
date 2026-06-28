from pathlib import Path

from kivy.lang import Builder
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen

import config
import ui.styles.theme as theme
from core import storage
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class NotificationRow(BoxLayout):
    pass


class NotificationsScreen(Screen):
    def on_pre_enter(self, *args) -> None:
        self.refresh()

    def refresh(self) -> None:
        box = self.ids.notifications_box
        box.clear_widgets()
        notifications = storage.load_notifications(config.LOCAL_USER_ID)
        self.ids.empty_label.opacity = 0 if notifications else 1
        for n in notifications:
            row = NotificationRow()
            row.ids.title_label.text = n.title
            row.ids.title_label.color = theme.TEXT_PRIMARY if n.read else theme.ACCENT_CYAN
            row.ids.body_label.text = n.body
            row.ids.dot.opacity = 0 if n.read else 1
            row.ids.row_btn.opacity = 0 if n.read else 1
            row.ids.row_btn.disabled = n.read
            row.ids.row_btn.bind(on_release=lambda *_a, nid=n.id: self._mark_read(nid))
            box.add_widget(row)

    def _mark_read(self, notification_id: str) -> None:
        storage.mark_notification_read(notification_id)
        self.refresh()

    def mark_all_read(self) -> None:
        for n in storage.load_notifications(config.LOCAL_USER_ID):
            storage.mark_notification_read(n.id)
        self.refresh()

    def go_back(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("home")
