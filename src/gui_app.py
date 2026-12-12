"""PySide6 desktop interface for Music Finder App v3."""

from __future__ import annotations

from html import escape as html_escape
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.config import SUPPORTED_EXTENSIONS
from src.gui_workers import DownloadWorker, RecognitionWorker


APP_STYLESHEET = """
QMainWindow, QWidget#centralWidget {
    background: #0b1220;
    color: #e8eef8;
    font-size: 13px;
}

QLabel {
    color: #dce7f5;
    background: transparent;
}
QLabel#metadataLabel {
    color: #c6d6eb;
    font-size: 13px;
}
QFrame#card {
    background: #121d30;
    border: 1px solid #26354d;
    border-radius: 15px;
}
QLabel#appTitle {
    color: #f5f8ff;
    font-size: 25px;
    font-weight: 700;
}
QLabel#subTitle, QLabel#muted {
    color: #9eacc2;
}
QLabel#filePath {
    color: #aebed3;
    font-size: 12px;
}
QLabel#sectionTitle {
    color: #dce7f7;
    font-size: 15px;
    font-weight: 650;
}
QLabel#trackTitle {
    color: #ffffff;
    font-size: 21px;
    font-weight: 700;
}
QLabel#trackArtist {
    color: #9ec5ff;
    font-size: 16px;
    font-weight: 600;
}
QLabel#coverArt {
    background: #1b2940;
    border: 1px solid #30435f;
    border-radius: 12px;
    color: #7890ae;
}
QPushButton {
    background: #243650;
    color: #eef5ff;
    border: 1px solid #38506f;
    border-radius: 9px;
    padding: 10px 17px;
    font-weight: 600;
}
QPushButton:hover { background: #304968; }
QPushButton:disabled {
    background: #1b283b;
    color: #66758b;
    border-color: #29384d;
}
QPushButton#primaryButton {
    background: #2874df;
    border: 1px solid #3986f3;
    color: white;
}
QPushButton#primaryButton:hover { background: #3886f4; }
QPushButton#primaryButton:disabled { background: #24436e; border-color: #2b4d79; }
QListWidget {
    background: #0e192a;
    color: #e7eef9;
    border: 1px solid #2b3a51;
    border-radius: 9px;
    padding: 5px;
    outline: none;
}
QListWidget::item {
    padding: 10px 8px;
    border-radius: 6px;
    border-bottom: 1px solid #1e2b40;
}
QListWidget::item:selected {
    background: #244b7d;
    color: white;
}
QProgressBar {
    background: #0b1525;
    border: 1px solid #30415b;
    border-radius: 7px;
    height: 15px;
    text-align: center;
    color: #f3f7ff;
}
QProgressBar::chunk {
    background: #3184ef;
    border-radius: 6px;
}
"""


def _display_value(value) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, (dict, list, tuple)):
        return str(value)
    return str(value)


def _format_bytes(value: float | int | None) -> str:
    if value is None:
        return ""
    amount = float(value)
    for unit in ("B", "KB", "MB", "GB"):
        if amount < 1024 or unit == "GB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} GB"


def _make_question_icon() -> QPixmap:
    """Create a high-contrast question icon for dark message dialogs."""
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(QPen(QColor("#79b8ff"), 2))
    painter.setBrush(QColor("#2874df"))
    painter.drawEllipse(3, 3, 42, 42)

    font = QFont("Arial")
    font.setPixelSize(30)
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor("#ffffff"))
    painter.drawText(
        pixmap.rect(),
        Qt.AlignmentFlag.AlignCenter,
        "?",
    )
    painter.end()
    return pixmap


class MusicFinderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Music Finder App")
        self.setMinimumSize(560, 460)
        self.resize(980, 850)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setStyleSheet(APP_STYLESHEET)

        self.current_audio_path: Path | None = None
        self.current_track: dict | None = None
        self.candidates: list[dict] = []
        self.recognition_worker: RecognitionWorker | None = None
        self.download_worker: DownloadWorker | None = None
        self.cover_pixmap: QPixmap | None = None
        self._download_progress_max = 0

        self._build_ui()
        self._set_idle_state()

    def _build_ui(self) -> None:
        # A scroll area keeps the complete interface reachable when the window
        # is resized to a small or half-screen size.
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet(
            "QScrollArea { background: #0b1220; border: none; }"
            "QScrollArea QWidget#qt_scrollarea_viewport { background: #0b1220; }"
        )
        self.setCentralWidget(self.scroll_area)

        central = QWidget()
        central.setObjectName("centralWidget")
        central.setMinimumWidth(0)
        self.scroll_area.setWidget(central)

        page = QVBoxLayout(central)
        self.page_layout = page
        page.setContentsMargins(25, 22, 25, 22)
        page.setSpacing(14)

        header = QVBoxLayout()
        title = QLabel("Music Finder")
        title.setObjectName("appTitle")
        subtitle = QLabel("شناسایی قطعه موسیقی و پیدا کردن نسخه کامل آن")
        subtitle.setObjectName("subTitle")
        header.addWidget(title)
        header.addWidget(subtitle)
        page.addLayout(header)

        file_card = self._make_card()
        self.file_layout = QHBoxLayout(file_card)
        file_layout = self.file_layout
        file_layout.setContentsMargins(17, 14, 17, 14)
        # Keep the file title and selected path on one horizontal baseline.
        # This avoids making the path sit noticeably lower than the picker
        # button when the full-width layout is active.
        file_text = QHBoxLayout()
        file_text.setContentsMargins(0, 0, 0, 0)
        file_text.setSpacing(10)
        file_title = QLabel("فایل صوتی نمونه")
        file_title.setObjectName("sectionTitle")
        file_title.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.file_label = QLabel("هنوز فایلی انتخاب نشده است")
        self.file_label.setObjectName("filePath")
        self.file_label.setWordWrap(True)
        self.file_label.setMinimumWidth(0)
        self.file_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self.file_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.file_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        file_text.addWidget(file_title, 0, Qt.AlignmentFlag.AlignVCenter)
        file_text.addWidget(self.file_label, 1, Qt.AlignmentFlag.AlignVCenter)
        self.choose_button = QPushButton("انتخاب فایل از دستگاه")
        self.choose_button.setObjectName("primaryButton")
        self.choose_button.clicked.connect(self._choose_audio_file)
        file_layout.addLayout(file_text, 1)
        file_layout.setAlignment(file_text, Qt.AlignmentFlag.AlignVCenter)
        file_layout.addWidget(self.choose_button)
        page.addWidget(file_card)

        details_card = self._make_card()
        self.details_layout = QHBoxLayout(details_card)
        details_layout = self.details_layout
        details_layout.setContentsMargins(17, 17, 17, 17)
        details_layout.setSpacing(18)

        self.cover_label = QLabel("♪")
        self.cover_label.setObjectName("coverArt")
        self.cover_label.setFixedSize(190, 190)
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        metadata = QVBoxLayout()
        metadata.setSpacing(7)
        self.track_status_label = QLabel("اطلاعات آهنگ پس از شناسایی اینجا نمایش داده می‌شود")
        self.track_status_label.setObjectName("muted")
        self.track_status_label.setWordWrap(True)
        self.track_title_label = QLabel("—")
        self.track_title_label.setObjectName("trackTitle")
        self.track_title_label.setWordWrap(True)
        self.track_artist_label = QLabel("—")
        self.track_artist_label.setObjectName("trackArtist")
        self.track_artist_label.setWordWrap(True)

        self.genre_label = QLabel("سبک موسیقی: —")
        self.genre_label.setObjectName("metadataLabel")
        self.album_label = QLabel("آلبوم: —")
        self.album_label.setObjectName("metadataLabel")
        self.isrc_label = QLabel("ISRC: —")
        self.isrc_label.setObjectName("metadataLabel")
        self.shazam_link_label = QLabel("")
        self.shazam_link_label.setWordWrap(True)
        self.shazam_link_label.setOpenExternalLinks(True)
        self.shazam_link_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.shazam_link_label.setStyleSheet("color: #82b8ff;")

        metadata.addWidget(self.track_status_label)
        metadata.addSpacing(5)
        metadata.addWidget(self.track_title_label)
        metadata.addWidget(self.track_artist_label)
        metadata.addSpacing(7)
        metadata.addWidget(self.genre_label)
        metadata.addWidget(self.album_label)
        metadata.addWidget(self.isrc_label)
        metadata.addWidget(self.shazam_link_label)
        metadata.addStretch(1)

        details_layout.addWidget(self.cover_label)
        details_layout.addLayout(metadata, 1)
        page.addWidget(details_card)

        matches_card = self._make_card()
        matches_layout = QVBoxLayout(matches_card)
        matches_layout.setContentsMargins(17, 15, 17, 15)
        matches_layout.setSpacing(9)
        matches_header = QHBoxLayout()
        matches_title = QLabel("نتایج پیدا شده")
        matches_title.setObjectName("sectionTitle")
        self.match_count_label = QLabel("۰ نتیجه")
        self.match_count_label.setObjectName("muted")
        matches_header.addWidget(matches_title)
        matches_header.addStretch(1)
        matches_header.addWidget(self.match_count_label)
        matches_layout.addLayout(matches_header)

        self.candidate_list = QListWidget()
        self.candidate_list.setMinimumHeight(155)
        self.candidate_list.setMaximumHeight(205)
        self.candidate_list.currentRowChanged.connect(self._on_candidate_selected)
        matches_layout.addWidget(self.candidate_list)

        self.candidate_hint = QLabel("پس از شناسایی آهنگ، نتایج YouTube و SoundCloud اینجا نمایش داده می‌شوند.")
        self.candidate_hint.setObjectName("muted")
        self.candidate_hint.setWordWrap(True)
        matches_layout.addWidget(self.candidate_hint)
        page.addWidget(matches_card, 1)

        bottom_card = self._make_card()
        bottom_layout = QVBoxLayout(bottom_card)
        bottom_layout.setContentsMargins(17, 14, 17, 14)
        bottom_layout.setSpacing(9)
        self.status_label = QLabel("یک فایل صوتی انتخاب کن تا شروع کنیم.")
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("آماده")
        self.progress_detail_label = QLabel("")
        self.progress_detail_label.setObjectName("muted")
        self.progress_detail_label.setWordWrap(True)

        action_row = QHBoxLayout()
        self.reset_button = QPushButton("انتخاب فایل دیگر")
        self.reset_button.clicked.connect(self._choose_audio_file)
        self.download_button = QPushButton("دانلود نتیجه انتخاب‌شده")
        self.download_button.setObjectName("primaryButton")
        self.download_button.clicked.connect(self._confirm_and_download)
        action_row.addWidget(self.reset_button)
        action_row.addStretch(1)
        action_row.addWidget(self.download_button)

        bottom_layout.addWidget(self.status_label)
        bottom_layout.addWidget(self.progress_bar)
        bottom_layout.addWidget(self.progress_detail_label)
        bottom_layout.addLayout(action_row)
        page.addWidget(bottom_card)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_responsive_layout()

    def _update_responsive_layout(self) -> None:
        """Reflow cards and reduce spacing when the window gets narrow."""
        if not hasattr(self, "details_layout"):
            return

        compact = self.width() < 900
        very_compact = self.width() < 680

        self.details_layout.setDirection(
            QBoxLayout.Direction.TopToBottom
            if compact
            else QBoxLayout.Direction.LeftToRight
        )
        self.details_layout.setSpacing(12 if compact else 18)
        cover_size = 145 if compact else 190
        self.cover_label.setFixedSize(cover_size, cover_size)

        # Keep the file picker usable on narrow windows; stack its controls
        # instead of squeezing the filename into an unreadable strip.
        self.file_layout.setDirection(
            QBoxLayout.Direction.TopToBottom
            if very_compact
            else QBoxLayout.Direction.LeftToRight
        )

        margin = 10 if very_compact else (15 if compact else 25)
        vertical_margin = 10 if compact else 22
        self.page_layout.setContentsMargins(
            margin, vertical_margin, margin, vertical_margin
        )
        self.page_layout.setSpacing(10 if compact else 14)

    def _show_message_box(
        self,
        icon: QMessageBox.Icon,
        title: str,
        message: str,
        buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.Ok,
        default_button: QMessageBox.StandardButton | None = None,
    ) -> QMessageBox.StandardButton:
        """Show a readable, application-themed message dialog on macOS."""
        dialog = QMessageBox(self)
        # Set this before configuring the dialog so Qt uses its stylesheet
        # instead of a native macOS alert with a conflicting light background.
        dialog.setOption(QMessageBox.Option.DontUseNativeDialog, True)
        if icon == QMessageBox.Icon.Question:
            # Native question-mark artwork can be nearly black on macOS.
            # Use a small, high-contrast accent icon for the dark dialog.
            dialog.setIconPixmap(_make_question_icon())
        else:
            dialog.setIcon(icon)
        dialog.setWindowTitle(title)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(message)
        dialog.setStandardButtons(buttons)
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        dialog.setMinimumWidth(420)
        dialog.setStyleSheet("""
            QMessageBox {
                background-color: #111d30;
                color: #edf4ff;
            }
            QMessageBox QLabel {
                color: #edf4ff;
                background-color: transparent;
                min-width: 340px;
            }
            QMessageBox QPushButton {
                background-color: #294766;
                color: #f5f8ff;
                border: 1px solid #496588;
                border-radius: 8px;
                padding: 8px 18px;
                min-width: 76px;
                font-weight: 600;
            }
            QMessageBox QPushButton:hover {
                background-color: #37618f;
            }
            QMessageBox QPushButton:default {
                background-color: #2874df;
                border-color: #3986f3;
            }
        """)
        if default_button is not None:
            dialog.setDefaultButton(default_button)
        return dialog.exec()

    @staticmethod
    def _make_card() -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        return card

    def _set_idle_state(self) -> None:
        self.download_button.setEnabled(False)
        self.reset_button.setEnabled(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("آماده")
        self.progress_detail_label.clear()

    def _choose_audio_file(self) -> None:
        if self._workers_running():
            self._show_message_box(
                QMessageBox.Icon.Information,
                "عملیات در حال اجرا",
                "ابتدا صبر کن عملیات فعلی تمام شود.",
            )
            return

        extensions = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS))
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "انتخاب قطعه موسیقی",
            str(Path.home()),
            f"فایل‌های صوتی پشتیبانی‌شده ({extensions});;همه فایل‌ها (*)",
        )
        if not file_path:
            return

        self._reset_result_view()
        self.current_audio_path = Path(file_path)
        self.file_label.setText(str(self.current_audio_path))
        self.status_label.setText("فایل انتخاب شد؛ شناسایی را شروع می‌کنیم…")
        self.choose_button.setEnabled(False)
        self.reset_button.setEnabled(False)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat("در حال پردازش…")

        self.recognition_worker = RecognitionWorker(file_path, self)
        self.recognition_worker.stage_changed.connect(self._set_status)
        self.recognition_worker.succeeded.connect(self._on_recognition_succeeded)
        self.recognition_worker.failed.connect(self._on_recognition_failed)
        self.recognition_worker.finished.connect(self._on_recognition_finished)
        self.recognition_worker.start()

    def _reset_result_view(self) -> None:
        self.current_track = None
        self.candidates = []
        self.cover_pixmap = None
        self.cover_label.setPixmap(QPixmap())
        self.cover_label.setText("♪")
        self.track_status_label.setText("در انتظار شناسایی")
        self.track_title_label.setText("—")
        self.track_artist_label.setText("—")
        self.genre_label.setText("سبک موسیقی: —")
        self.album_label.setText("آلبوم: —")
        self.isrc_label.setText("ISRC: —")
        self.shazam_link_label.clear()
        self.candidate_list.clear()
        self.candidate_hint.setText("نتایج جست‌وجو پس از شناسایی نمایش داده می‌شوند.")
        self.match_count_label.setText("۰ نتیجه")
        self.download_button.setEnabled(False)
        self.progress_detail_label.clear()
        self._download_progress_max = 0
        self.progress_bar.setValue(0)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setFormat("آماده")

    def _set_status(self, message: str) -> None:
        self.status_label.setText(message)

    def _on_recognition_succeeded(self, track: dict, candidates: list, cover_data: bytes) -> None:
        self.current_track = track
        title = track.get("title") or "عنوان نامشخص"
        artist = track.get("artist") or "هنرمند نامشخص"
        self.track_status_label.setText("آهنگ با موفقیت شناسایی شد")
        self.track_title_label.setText(title)
        self.track_artist_label.setText(artist)
        self.genre_label.setText(f"سبک موسیقی: {_display_value(track.get('genre'))}")
        self.album_label.setText(f"آلبوم: {_display_value(track.get('album'))}")
        self.isrc_label.setText(f"ISRC: {_display_value(track.get('isrc'))}")

        shazam_url = track.get("shazam_url")
        if shazam_url:
            safe_url = html_escape(str(shazam_url), quote=True)
            self.shazam_link_label.setText(f'<a href="{safe_url}">مشاهده آهنگ در Shazam</a>')
        else:
            self.shazam_link_label.clear()

        if cover_data:
            pixmap = QPixmap()
            if pixmap.loadFromData(cover_data):
                self.cover_pixmap = pixmap
                self._show_cover_pixmap()

        self.candidates = candidates or []
        self.candidate_list.clear()
        for candidate in self.candidates:
            provider = candidate.get("provider") or "Unknown source"
            candidate_title = candidate.get("title") or "Untitled result"
            uploader = candidate.get("uploader") or candidate.get("channel") or ""
            score = candidate.get("score", 0)
            line = f"{provider}  ·  {candidate_title}"
            if uploader:
                line += f"\n{uploader}  ·  امتیاز تطبیق: {score}/100"
            else:
                line += f"\nامتیاز تطبیق: {score}/100"
            item = QListWidgetItem(line)
            item.setSizeHint(QSize(0, 62 if uploader else 42))
            item.setData(Qt.ItemDataRole.UserRole, candidate)
            self.candidate_list.addItem(item)

        self.match_count_label.setText(f"{len(self.candidates)} نتیجه")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("شناسایی کامل شد")
        self.choose_button.setEnabled(True)
        self.reset_button.setEnabled(True)

        if self.candidates:
            self.candidate_hint.setText("نتیجه مناسب را انتخاب کن؛ سپس دکمه دانلود را بزن. پیش از شروع دانلود، پوشه مقصد را انتخاب می‌کنی.")
            self.candidate_list.setCurrentRow(0)
            self.status_label.setText("آهنگ پیدا شد. مشخصات را بررسی و نتیجه موردنظر را انتخاب کن.")
        else:
            self.candidate_hint.setText("آهنگ شناسایی شد، اما نتیجه قابل استفاده‌ای در YouTube یا SoundCloud پیدا نشد.")
            self.status_label.setText("شناسایی موفق بود، اما جست‌وجوی منبع دانلود نتیجه‌ای نداشت.")

    def _show_cover_pixmap(self) -> None:
        if self.cover_pixmap:
            scaled = self.cover_pixmap.scaled(
                self.cover_label.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.cover_label.setPixmap(scaled)
            self.cover_label.setText("")

    def _on_recognition_failed(self, message: str) -> None:
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("ناموفق")
        self.status_label.setText(message)
        self.choose_button.setEnabled(True)
        self.reset_button.setEnabled(True)
        self._show_message_box(
            QMessageBox.Icon.Warning, "شناسایی ناموفق", message
        )

    def _on_recognition_finished(self) -> None:
        self.recognition_worker = None

    def _on_candidate_selected(self, row: int) -> None:
        valid = 0 <= row < len(self.candidates)
        self.download_button.setEnabled(valid and self.download_worker is None)
        if valid:
            candidate = self.candidates[row]
            self.candidate_hint.setText(
                f"انتخاب فعلی: {candidate.get('provider', 'منبع نامشخص')} — "
                f"{candidate.get('title', 'عنوان نامشخص')}\n"
                "برای شروع، دانلود را تأیید کن."
            )

    def _confirm_and_download(self) -> None:
        row = self.candidate_list.currentRow()
        if row < 0 or row >= len(self.candidates):
            self._show_message_box(
                QMessageBox.Icon.Information,
                "انتخاب نتیجه",
                "ابتدا یکی از نتایج را انتخاب کن.",
            )
            return

        candidate = self.candidates[row]
        description = (
            f"آیا می‌خواهی این نتیجه دانلود شود؟\n\n"
            f"{candidate.get('title', 'Unknown title')}\n"
            f"منبع: {candidate.get('provider', 'Unknown')}\n"
            f"امتیاز تطبیق: {candidate.get('score', 0)}/100"
        )
        answer = self._show_message_box(
            QMessageBox.Icon.Question,
            "تأیید دانلود",
            description,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        destination = QFileDialog.getExistingDirectory(
            self,
            "انتخاب پوشه ذخیره آهنگ",
            str(Path.home()),
            QFileDialog.Option.ShowDirsOnly,
        )
        if not destination:
            return

        self.download_button.setEnabled(False)
        self.choose_button.setEnabled(False)
        self.reset_button.setEnabled(False)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat("در حال آماده‌سازی دانلود…")
        self.progress_detail_label.setText(f"مسیر ذخیره: {destination}")
        self.status_label.setText("دانلود در حال شروع است…")

        self.download_worker = DownloadWorker(self.candidates, row, destination, self)
        self.download_worker.stage_changed.connect(self._set_status)
        self.download_worker.attempt_started.connect(self._on_download_attempt_started)
        self.download_worker.progress_changed.connect(self._on_download_progress)
        self.download_worker.succeeded.connect(self._on_download_succeeded)
        self.download_worker.failed.connect(self._on_download_failed)
        self.download_worker.finished.connect(self._on_download_finished)
        self.download_worker.start()

    def _on_download_attempt_started(self) -> None:
        """Reset the progress indicator only when a new source is tried."""
        self._download_progress_max = 0
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat("در حال دریافت اطلاعات دانلود…")
        self.progress_detail_label.clear()

    def _on_download_progress(self, data: dict) -> None:
        percent = data.get("percent")
        status = data.get("status")
        if percent is None:
            # Keep a known percentage visible if yt-dlp temporarily omits its
            # estimate; do not switch a determinate bar back to busy mode.
            if self.progress_bar.maximum() == 0:
                self.progress_bar.setFormat("در حال دریافت داده…")
            else:
                self.progress_bar.setFormat(
                    f"{self._download_progress_max}% · در حال دریافت داده…"
                )
        else:
            self.progress_bar.setRange(0, 100)
            reported = max(0, min(100, int(float(percent))))
            value = max(self._download_progress_max, reported)
            self._download_progress_max = value
            self.progress_bar.setValue(value)
            self.progress_bar.setFormat(f"{value}%")

        details = []
        speed = _format_bytes(data.get("speed"))
        if speed:
            details.append(f"سرعت: {speed}/s")
        eta = data.get("eta")
        if eta is not None:
            details.append(f"زمان باقی‌مانده: {int(eta)} ثانیه")
        downloaded = _format_bytes(data.get("downloaded_bytes"))
        total = _format_bytes(data.get("total_bytes"))
        if total:
            details.append(f"{downloaded} از {total}")
        if status == "finished":
            self.status_label.setText("دریافت صدا تمام شد؛ در حال تبدیل به MP3…")
        if details:
            self.progress_detail_label.setText("  ·  ".join(details))

    def _on_download_succeeded(self, output_path: str, candidate: dict) -> None:
        self._download_progress_max = 100
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("دانلود کامل شد")
        self.status_label.setText("آهنگ با موفقیت دانلود و به MP3 تبدیل شد.")
        self.progress_detail_label.setText(f"فایل ذخیره‌شده: {output_path}")
        self._show_message_box(
            QMessageBox.Icon.Information,
            "دانلود موفق",
            f"دانلود با موفقیت انجام شد.\n\nمسیر فایل:\n{output_path}",
        )

    def _on_download_failed(self, message: str) -> None:
        self._download_progress_max = 0
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("دانلود ناموفق")
        self.status_label.setText("دانلود کامل نشد. می‌توانی نتیجه دیگری را انتخاب و دوباره امتحان کنی.")
        self._show_message_box(QMessageBox.Icon.Warning, "خطا در دانلود", message)

    def _on_download_finished(self) -> None:
        self.download_worker = None
        self.choose_button.setEnabled(True)
        self.reset_button.setEnabled(True)
        row = self.candidate_list.currentRow()
        self.download_button.setEnabled(0 <= row < len(self.candidates))

    def _workers_running(self) -> bool:
        return bool(
            (self.recognition_worker and self.recognition_worker.isRunning())
            or (self.download_worker and self.download_worker.isRunning())
        )

    def closeEvent(self, event) -> None:
        if self._workers_running():
            self._show_message_box(
                QMessageBox.Icon.Information,
                "عملیات در حال اجرا",
                "برای جلوگیری از قطع یا خراب شدن عملیات، بعد از پایان شناسایی یا دانلود پنجره را ببند.",
            )
            event.ignore()
            return
        event.accept()


def run_gui() -> int:
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Music Finder App")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    window = MusicFinderWindow()
    window.show()
    return app.exec()
