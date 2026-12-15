"""
Drag & Drop file selection widget for IFC files.
Matches the minimalist, restrained styling of IFC Coordinator with no emojis.
"""
import os
from typing import Optional
from PySide6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QWidget,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QMouseEvent


class FileDropWidget(QFrame):
    file_selected = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(90)
        self.setCursor(Qt.PointingHandCursor)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(16, 12, 16, 12)
        self.main_layout.setAlignment(Qt.AlignCenter)

        # Empty state layout
        self.empty_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_layout.setSpacing(4)

        self.prompt_label = QLabel("Перетащите сюда файл .ifc или нажмите для выбора")
        self.prompt_label.setObjectName("dropPrompt")
        self.prompt_label.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(self.prompt_label)

        self.sub_label = QLabel("Поддерживаются форматы .ifc")
        self.sub_label.setObjectName("dropSubtitle")
        self.sub_label.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(self.sub_label)

        self.main_layout.addWidget(self.empty_widget)

        # Loaded state widget
        self.loaded_widget = QWidget()
        loaded_layout = QHBoxLayout(self.loaded_widget)
        loaded_layout.setContentsMargins(8, 4, 8, 4)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(3)
        self.file_name_label = QLabel("model.ifc")
        self.file_name_label.setObjectName("dropFileName")
        info_layout.addWidget(self.file_name_label)

        self.file_details_label = QLabel("Схема: IFC4 • Размер: 12.4 МБ • Элементов: 1,420")
        self.file_details_label.setObjectName("dropFileDetails")
        info_layout.addWidget(self.file_details_label)
        loaded_layout.addLayout(info_layout)

        loaded_layout.addStretch()

        self.change_file_btn = QPushButton("Выбрать другой файл...")
        self.change_file_btn.setObjectName("secondaryBtn")
        self.change_file_btn.clicked.connect(self._open_file_dialog)
        loaded_layout.addWidget(self.change_file_btn)

        self.main_layout.addWidget(self.loaded_widget)
        self.loaded_widget.setVisible(False)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and self.empty_widget.isVisible():
            self._open_file_dialog()
        super().mousePressEvent(event)

    def _open_file_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите IFC файл 3D модели",
            "",
            "BIM IFC Files (*.ifc);;All Files (*.*)",
        )
        if file_path:
            self.file_selected.emit(file_path)

    def set_file_loaded(self, file_name: str, size_mb: float, schema: str, total_elements: int):
        self.empty_widget.setVisible(False)
        self.loaded_widget.setVisible(True)
        self.file_name_label.setText(file_name)
        self.file_details_label.setText(
            f"Схема: {schema}  •  Размер: {size_mb} МБ  •  Всего элементов: {total_elements:,}"
        )

    def reset(self):
        self.empty_widget.setVisible(True)
        self.loaded_widget.setVisible(False)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if any(u.toLocalFile().lower().endswith(".ifc") for u in urls):
                event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            f_path = url.toLocalFile()
            if f_path.lower().endswith(".ifc"):
                self.file_selected.emit(f_path)
                break
