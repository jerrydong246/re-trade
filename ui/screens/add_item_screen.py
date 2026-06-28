import shutil
from pathlib import Path

from kivy.lang import Builder
from kivy.properties import NumericProperty
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen

import config
import ui.styles.theme as theme
from core.models import CATEGORIES, Listing, ListingCondition, ListingKind, category_label
from core.storage import add_listing
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>
from ui.widgets.progress_dot import ProgressDot  # noqa: F401 — registers <ProgressDot>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

USER_PHOTOS_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "images" / "user"
CATEGORY_LABELS = [c["label"] for c in CATEGORIES]
CONDITION_LABELS = ["New", "Like New", "Good", "Fair"]
CONDITION_MAP = {
    "New": ListingCondition.NEW, "Like New": ListingCondition.LIKE_NEW,
    "Good": ListingCondition.GOOD, "Fair": ListingCondition.FAIR,
}

STEP_TITLES = [
    "What is it called?",
    "Add a photo",
    "Type & category",
    "Describe it",
    "Tags & what you'd want back",
    "Quantity",
    "Preview & confirm",
]
LAST_STEP = len(STEP_TITLES) - 1


class AddItemScreen(Screen):
    selected_kind: ListingKind = ListingKind.GOOD
    step = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selected_photo_paths: list[str] = []

    def on_pre_enter(self, *args) -> None:
        if not self.ids.category_spinner.values:
            self.ids.category_spinner.values = CATEGORY_LABELS
            self.ids.category_spinner.text = CATEGORY_LABELS[-1]
            self.ids.condition_spinner.values = CONDITION_LABELS
            self.ids.condition_spinner.text = "Good"
        self.step = 0
        self._update_requirements_visibility()
        self._render_step()

    def on_leave(self, *args) -> None:
        # Reset on any way out (Back, successful save, navigating away
        # directly) so a half-filled form is never still sitting there
        # next time the user opens this screen.
        self._reset_form()

    # ── Step navigation ──────────────────────────────────────────────────────

    def _render_step(self) -> None:
        for i in range(len(STEP_TITLES)):
            box = self.ids[f"step_{i}_box"]
            active = i == self.step
            box.opacity = 1 if active else 0
            box.height = box.minimum_height if active else 0
        self.ids.step_title.text = STEP_TITLES[self.step]
        self.ids.step_counter.text = f"Step {self.step + 1} of {len(STEP_TITLES)}"
        for i, dot in enumerate(self.ids.progress_dots.children[::-1]):
            dot.active = i <= self.step
        self.ids.back_step_btn.opacity = 0 if self.step == 0 else 1
        self.ids.back_step_btn.disabled = self.step == 0
        self.ids.next_step_btn.text = "Save to My Items" if self.step == LAST_STEP else "Next"
        if self.step == LAST_STEP:
            self._render_preview()

    def next_step(self) -> None:
        if self.step == 0 and not self.ids.name_input.text.strip():
            self.ids.status_label.text = "Please enter a name first."
            return
        self.ids.status_label.text = ""
        if self.step == LAST_STEP:
            self.save_item()
            return
        self.step += 1
        self._render_step()

    def prev_step(self) -> None:
        if self.step > 0:
            self.step -= 1
            self._render_step()

    def _render_preview(self) -> None:
        name = self.ids.name_input.text.strip() or "(no name yet)"
        is_service = self.selected_kind == ListingKind.SERVICE
        category = self.ids.category_spinner.text
        condition = self.ids.condition_spinner.text
        qty = self.ids.quantity_value.text

        self.ids.preview_name.text = name
        self.ids.preview_type.text = "Service" if is_service else "Good"
        self.ids.preview_type.color = theme.TYPE_SERVICES if is_service else theme.TYPE_GOODS
        self.ids.preview_meta.text = f"{category}  *  {condition}  *  Qty: {qty}"
        self.ids.preview_description.text = self.ids.description_input.text.strip() or "(no description)"
        wants = self.ids.wants_input.text.strip()
        self.ids.preview_wants.text = f"Wants in return: {wants}" if wants else "Open to offers."
        photo_count = len(self.selected_photo_paths)
        self.ids.preview_photo_note.text = (
            f"{photo_count} photo(s) attached" if photo_count else "No photo attached yet"
        )

    # ── Photos ───────────────────────────────────────────────────────────────

    def pick_photo(self) -> None:
        chooser = FileChooserIconView(filters=["*.png", "*.jpg", "*.jpeg"])
        popup = Popup(title="Choose a photo (add more for multiple angles)", content=chooser, size_hint=(0.9, 0.9))

        def choose(_instance, selection, _touch):
            if selection:
                self._add_photo(selection[0])
                popup.dismiss()

        chooser.bind(on_submit=choose)
        popup.open()

    def _add_photo(self, source_path: str) -> None:
        USER_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
        dest = USER_PHOTOS_DIR / Path(source_path).name
        shutil.copy(source_path, dest)
        self.selected_photo_paths.append(str(dest))
        self._render_thumbnails()

    def _render_thumbnails(self) -> None:
        row = self.ids.photo_row
        row.clear_widgets()
        for path in self.selected_photo_paths:
            row.add_widget(Image(source=path, size_hint=(None, None), size=(64, 64)))
        count = len(self.selected_photo_paths)
        self.ids.photo_btn.text = f"+ Add Photo ({count} added)" if count else "+ Add Photo"

    # ── Type / category ──────────────────────────────────────────────────────

    def set_kind(self, kind_str: str) -> None:
        self.selected_kind = ListingKind.GOOD if kind_str == "Good" else ListingKind.SERVICE
        self._update_requirements_visibility()

    def _update_requirements_visibility(self) -> None:
        is_service = self.selected_kind == ListingKind.SERVICE
        self.ids.requirements_input.size_hint_y = None
        self.ids.requirements_input.height = 44 if is_service else 0
        self.ids.requirements_input.opacity = 1 if is_service else 0
        self.ids.requirements_input.disabled = not is_service

    # ── Quantity ─────────────────────────────────────────────────────────────

    def adjust_quantity(self, delta: int) -> None:
        current = int(self.ids.quantity_value.text or "1")
        self.ids.quantity_value.text = str(max(1, current + delta))

    # ── Save ─────────────────────────────────────────────────────────────────

    def save_item(self) -> None:
        name = self.ids.name_input.text.strip()
        description = self.ids.description_input.text.strip()
        tags = [t.strip() for t in self.ids.tags_input.text.split(",") if t.strip()]
        wants_tags = [t.strip() for t in self.ids.wants_tags_input.text.split(",") if t.strip()]
        wants = self.ids.wants_input.text.strip()

        if not name:
            self.ids.status_label.text = "Please enter a name."
            self.step = 0
            self._render_step()
            return

        category = next((c["key"] for c in CATEGORIES if c["label"] == self.ids.category_spinner.text), "misc")
        condition = CONDITION_MAP.get(self.ids.condition_spinner.text, ListingCondition.GOOD)
        quantity = int(self.ids.quantity_value.text or "1")

        listing = Listing(
            owner_id=config.LOCAL_USER_ID,
            name=name,
            description=description,
            kind=self.selected_kind,
            category=category,
            condition=condition,
            tags=tags,
            wants=wants,
            wants_tags=wants_tags,
            requirements=self.ids.requirements_input.text.strip() if self.selected_kind == ListingKind.SERVICE else "",
            photo_paths=list(self.selected_photo_paths),
            quantity=quantity,
        )
        saved_photos = list(self.selected_photo_paths)
        add_listing(listing)

        # Cutscene: item added to backpack, then navigate
        from ui.utils.photo_urls import photo_url_for
        from ui.widgets.trade_animation_overlay import show_add_to_backpack

        img = saved_photos[0] if saved_photos else photo_url_for(name, category)

        def _go_backpack():
            from kivy.app import App
            App.get_running_app().switch_screen("backpack")

        show_add_to_backpack(item_name=name, item_img=img, on_done=_go_backpack)

    def _reset_form(self) -> None:
        self.ids.name_input.text = ""
        self.ids.description_input.text = ""
        self.ids.tags_input.text = ""
        self.ids.wants_input.text = ""
        self.ids.wants_tags_input.text = ""
        self.ids.requirements_input.text = ""
        self.ids.quantity_value.text = "1"
        self.ids.status_label.text = ""
        self.ids.photo_row.clear_widgets()
        self.ids.photo_btn.text = "+ Add Photo"
        self.selected_photo_paths = []
        self.step = 0
