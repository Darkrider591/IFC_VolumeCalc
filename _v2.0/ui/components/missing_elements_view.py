"""
View for inspecting elements that lack the selected attribute (BIM defects).
Shows GlobalId, IFC Class, Name, Storey, and allows copying GUIDs for BIM authoring tools.
Uses virtualized QTableView and custom QAbstractTableModel for instant rendering of 50k+ items.
"""
from typing import Any, Dict, List, Optional
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QHeaderView,
    QApplication,
    QMessageBox,
)
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QTimer
from PySide6.QtGui import QBrush, QColor


class MissingElementsTableModel(QAbstractTableModel):
    HEADERS = [
        "№",
        "GlobalId (GUID)",
        "Класс IFC",
        "Имя элемента",
        "Марка / Tag",
        "Этаж / Уровень",
        "Тип элемента",
        "Проблема / Значение",
    ]
    KEYS = ["_idx", "global_id", "ifc_class", "name", "tag", "storey", "element_type", "problem"]

    def __init__(self, elements: Optional[List[Dict[str, str]]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._data: List[Dict[str, str]] = elements or []

    def set_elements(self, elements: List[Dict[str, str]]):
        self.beginResetModel()
        self._data = elements
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._data)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self.HEADERS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if section < len(self.HEADERS):
                return self.HEADERS[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self._data):
            return None

        col = index.column()
        row = index.row()

        if role == Qt.DisplayRole:
            if col == 0:
                return str(row + 1)
            key = self.KEYS[col]
            if key == "problem":
                return self._data[row].get(key, "Отсутствует (пусто)")
            return self._data[row].get(key, "")

        elif role == Qt.TextAlignmentRole:
            if col == 0:
                return int(Qt.AlignCenter | Qt.AlignVCenter)
            return int(Qt.AlignLeft | Qt.AlignVCenter)

        elif role == Qt.ForegroundRole:
            if col == 7:
                prob = self._data[row].get("problem", "")
                if prob.startswith("Текст вместо числа"):
                    return QBrush(QColor("#EF4444"))

        return None


class MissingElementsView(QWidget):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._all_elements: List[Dict[str, str]] = []
        self._current_attr_name: str = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Top toolbar
        toolbar = QHBoxLayout()
        self.title_label = QLabel("Элементы без атрибута: 0")
        self.title_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #F87171;")
        toolbar.addWidget(self.title_label)

        toolbar.addStretch()

        # Search debounce timer (250 ms)
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(250)
        self._search_timer.timeout.connect(self._filter_table)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по GUID, имени, классу...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedWidth(260)
        self.search_input.textChanged.connect(lambda: self._search_timer.start(250))
        toolbar.addWidget(self.search_input)

        self.copy_btn = QPushButton("Копировать выбранные GUID")
        self.copy_btn.setObjectName("secondaryBtn")
        self.copy_btn.clicked.connect(self._copy_selected_guids)
        toolbar.addWidget(self.copy_btn)

        layout.addLayout(toolbar)

        # Virtualized Table View
        self.model = MissingElementsTableModel([], self)
        self.table = QTableView(self)
        self.table.setModel(self.model)

        # Header and styling configuration
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setSelectionMode(QTableView.ExtendedSelection)
        self.table.setAlternatingRowColors(True)

        # Set default optimal column widths (instant, zero overhead)
        self.table.setColumnWidth(0, 55)   # №
        self.table.setColumnWidth(1, 200)  # GlobalId
        self.table.setColumnWidth(2, 140)  # Class
        self.table.setColumnWidth(3, 180)  # Name
        self.table.setColumnWidth(4, 100)  # Tag
        self.table.setColumnWidth(5, 110)  # Storey
        self.table.setColumnWidth(6, 150)  # Element Type

        layout.addWidget(self.table)

    def set_missing_elements(self, elements: List[Dict[str, str]], attr_name: str = ""):
        self._all_elements = elements
        self._current_attr_name = attr_name
        count = len(elements)
        invalid_cnt = sum(1 for e in elements if e.get("problem", "").startswith("Текст вместо числа"))
        if invalid_cnt > 0:
            empty_cnt = count - invalid_cnt
            self.title_label.setText(
                f"Дефекты '{attr_name}': {count:,} шт. (ошибки типа: {invalid_cnt:,}, пусто: {empty_cnt:,})"
            )
        else:
            self.title_label.setText(f"Элементы без атрибута '{attr_name}': {count:,} шт.")
        
        # If search input has text, apply filter; else display directly
        query = self.search_input.text().strip().lower()
        if query:
            self._filter_table()
        else:
            self.model.set_elements(elements)

    def _filter_table(self):
        query = self.search_input.text().strip().lower()
        if not query:
            filtered = self._all_elements
        else:
            filtered = [
                e for e in self._all_elements
                if any(query in str(v).lower() for v in e.values())
            ]
        self.model.set_elements(filtered)

    def _copy_selected_guids(self):
        selection_model = self.table.selectionModel()
        if not selection_model or not selection_model.hasSelection():
            QMessageBox.information(self, "Копирование", "Пожалуйста, выделите строки для копирования GUID.")
            return

        selected_rows = sorted(set(idx.row() for idx in selection_model.selectedRows()))
        if not selected_rows:
            QMessageBox.information(self, "Копирование", "Пожалуйста, выделите строки для копирования GUID.")
            return

        displayed_data = self.model._data
        guids = []
        for r in selected_rows:
            if 0 <= r < len(displayed_data):
                guid = displayed_data[r].get("global_id", "")
                if guid:
                    guids.append(guid)

        if not guids:
            return

        text_to_copy = "\n".join(guids)
        QApplication.clipboard().setText(text_to_copy)
        QMessageBox.information(
            self,
            "Успешно скопировано",
            f"Скопировано {len(guids)} GlobalId в буфер обмена.\nИх можно вставить в поле поиска/фильтрации BIM-программы."
        )
