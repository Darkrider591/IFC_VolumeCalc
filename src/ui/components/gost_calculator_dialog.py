"""
GOST / STO Metal Profile Mass Calculator Dialog.
Allows selecting standard Russian rolled steel profiles (I-beams, channels, angles, pipes, plates)
and calculating exact element mass based on length/dimensions and quantity.
"""
from typing import Optional
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFormLayout,
    QLabel,
    QComboBox,
    QDoubleSpinBox,
    QSpinBox,
    QPushButton,
    QFrame,
    QApplication,
    QRadioButton,
    QButtonGroup,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from src.core.gost_profiles import (
    GOST_PROFILES_DATABASE,
    get_profile_types,
    get_standards_for_type,
    get_profiles,
    calculate_profile_mass,
    calculate_plate_mass,
    STEEL_DENSITY_KG_M3,
)


class GostCalculatorDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Калькулятор массы металлопроката (ГОСТ)")
        self.resize(560, 620)
        self.setMinimumSize(480, 520)

        self._calculated_single_kg = 0.0
        self._calculated_total_kg = 0.0

        self._setup_ui()
        self._populate_profile_types()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(14)

        # Header Title
        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        self.title_label = QLabel("Калькулятор массы по ГОСТ")
        self.title_label.setObjectName("calcHeaderTitle")
        title_box.addWidget(self.title_label)

        self.subtitle_label = QLabel("Справочник сортамента и автоматический расчет массы элементов")
        self.subtitle_label.setObjectName("calcSubtitle")
        title_box.addWidget(self.subtitle_label)
        main_layout.addLayout(title_box)

        # 1. Profile Selection Card
        profile_frame = QFrame()
        profile_frame.setObjectName("card")
        profile_layout = QFormLayout(profile_frame)
        profile_layout.setContentsMargins(14, 12, 14, 12)
        profile_layout.setSpacing(10)

        # Type
        self.type_combo = QComboBox()
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        profile_layout.addRow("Тип профиля:", self.type_combo)

        # Standard / GOST
        self.standard_combo = QComboBox()
        self.standard_combo.currentIndexChanged.connect(self._on_standard_changed)
        profile_layout.addRow("Стандарт / ГОСТ:", self.standard_combo)

        # Profile / Size
        self.profile_combo = QComboBox()
        self.profile_combo.currentIndexChanged.connect(self._on_profile_changed)
        profile_layout.addRow("Профиль / Номер:", self.profile_combo)

        # Description / Dimensions
        self.desc_label = QLabel("—")
        self.desc_label.setObjectName("calcDesc")
        profile_layout.addRow("Размеры сечения:", self.desc_label)

        main_layout.addWidget(profile_frame)

        # 2. Dimensions & Length Inputs Card
        self.params_frame = QFrame()
        self.params_frame.setObjectName("card")
        params_layout = QVBoxLayout(self.params_frame)
        params_layout.setContentsMargins(14, 12, 14, 12)
        params_layout.setSpacing(10)

        # Linear Profile Inputs Container
        self.linear_widget = QWidget()
        linear_layout = QFormLayout(self.linear_widget)
        linear_layout.setContentsMargins(0, 0, 0, 0)
        linear_layout.setSpacing(8)

        # Mass per meter input
        self.mass_m_spin = QDoubleSpinBox()
        self.mass_m_spin.setRange(0.001, 10000.0)
        self.mass_m_spin.setDecimals(3)
        self.mass_m_spin.setSuffix(" кг/м")
        self.mass_m_spin.valueChanged.connect(self._recalculate)
        linear_layout.addRow("Масса 1 пог. м:", self.mass_m_spin)

        # Length input with unit toggle
        length_row = QHBoxLayout()
        self.length_spin = QDoubleSpinBox()
        self.length_spin.setRange(0.001, 100000.0)
        self.length_spin.setDecimals(3)
        self.length_spin.setValue(6.0)
        self.length_spin.valueChanged.connect(self._recalculate)
        length_row.addWidget(self.length_spin, 1)

        self.unit_m_radio = QRadioButton("м")
        self.unit_m_radio.setChecked(True)
        self.unit_m_radio.toggled.connect(self._on_unit_toggled)
        self.unit_mm_radio = QRadioButton("мм")

        unit_group = QButtonGroup(self)
        unit_group.addButton(self.unit_m_radio)
        unit_group.addButton(self.unit_mm_radio)

        length_row.addWidget(self.unit_m_radio)
        length_row.addWidget(self.unit_mm_radio)
        linear_layout.addRow("Длина элемента:", length_row)

        params_layout.addWidget(self.linear_widget)

        # Plate / Sheet Inputs Container (hidden by default)
        self.plate_widget = QWidget()
        plate_layout = QFormLayout(self.plate_widget)
        plate_layout.setContentsMargins(0, 0, 0, 0)
        plate_layout.setSpacing(8)

        self.plate_len_spin = QDoubleSpinBox()
        self.plate_len_spin.setRange(1.0, 100000.0)
        self.plate_len_spin.setValue(1000.0)
        self.plate_len_spin.setSuffix(" мм")
        self.plate_len_spin.valueChanged.connect(self._recalculate)
        plate_layout.addRow("Длина пластины (L):", self.plate_len_spin)

        self.plate_width_spin = QDoubleSpinBox()
        self.plate_width_spin.setRange(1.0, 100000.0)
        self.plate_width_spin.setValue(500.0)
        self.plate_width_spin.setSuffix(" мм")
        self.plate_width_spin.valueChanged.connect(self._recalculate)
        plate_layout.addRow("Ширина пластины (B):", self.plate_width_spin)

        self.plate_thick_spin = QDoubleSpinBox()
        self.plate_thick_spin.setRange(0.1, 500.0)
        self.plate_thick_spin.setValue(10.0)
        self.plate_thick_spin.setSuffix(" мм")
        self.plate_thick_spin.valueChanged.connect(self._recalculate)
        plate_layout.addRow("Толщина листа (t):", self.plate_thick_spin)

        params_layout.addWidget(self.plate_widget)
        self.plate_widget.setVisible(False)

        # Quantity row (shared)
        qty_layout = QHBoxLayout()
        qty_label = QLabel("Количество элементов:")
        qty_layout.addWidget(qty_label)
        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(1, 1000000)
        self.qty_spin.setValue(1)
        self.qty_spin.setSuffix(" шт.")
        self.qty_spin.valueChanged.connect(self._recalculate)
        qty_layout.addWidget(self.qty_spin)
        params_layout.addLayout(qty_layout)

        main_layout.addWidget(self.params_frame)

        # 3. Calculation Result Card
        result_frame = QFrame()
        result_frame.setObjectName("calcResultCard")
        res_layout = QVBoxLayout(result_frame)
        res_layout.setContentsMargins(16, 14, 16, 14)
        res_layout.setSpacing(8)

        res_title = QLabel("РЕЗУЛЬТАТ РАСЧЕТА")
        res_title.setObjectName("calcResultTitle")
        res_layout.addWidget(res_title)

        grid_res = QGridLayout()
        grid_res.setHorizontalSpacing(14)
        grid_res.setVerticalSpacing(6)

        grid_res.addWidget(QLabel("Масса 1 элемента:"), 0, 0)
        self.res_single_label = QLabel("0.000 кг")
        self.res_single_label.setObjectName("calcSingleValue")
        grid_res.addWidget(self.res_single_label, 0, 1)

        grid_res.addWidget(QLabel("Общая масса партии:"), 1, 0)
        self.res_total_label = QLabel("0.000 кг")
        self.res_total_label.setObjectName("calcTotalValue")
        grid_res.addWidget(self.res_total_label, 1, 1)

        self.res_tonnes_label = QLabel("(0.000 т)")
        self.res_tonnes_label.setObjectName("calcTonnesValue")
        grid_res.addWidget(self.res_tonnes_label, 2, 1)

        res_layout.addLayout(grid_res)
        main_layout.addWidget(result_frame)

        # 4. Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.copy_btn = QPushButton("Копировать массу (кг)")
        self.copy_btn.clicked.connect(self._copy_kg)
        btn_layout.addWidget(self.copy_btn)

        self.copy_t_btn = QPushButton("Копировать (т)")
        self.copy_t_btn.setObjectName("secondaryBtn")
        self.copy_t_btn.clicked.connect(self._copy_t)
        btn_layout.addWidget(self.copy_t_btn)

        btn_layout.addStretch()

        close_btn = QPushButton("Закрыть")
        close_btn.setObjectName("secondaryBtn")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        main_layout.addLayout(btn_layout)

    def _populate_profile_types(self):
        types = get_profile_types()
        self.type_combo.blockSignals(True)
        self.type_combo.clear()
        self.type_combo.addItems(types)
        self.type_combo.blockSignals(False)
        self._on_type_changed()

    def _on_type_changed(self):
        ptype = self.type_combo.currentText()
        is_plate = "Пластина" in ptype or "Лист" in ptype
        self.plate_widget.setVisible(is_plate)
        self.linear_widget.setVisible(not is_plate)

        standards = get_standards_for_type(ptype)
        self.standard_combo.blockSignals(True)
        self.standard_combo.clear()
        self.standard_combo.addItems(standards)
        self.standard_combo.blockSignals(False)
        self._on_standard_changed()

    def _on_standard_changed(self):
        ptype = self.type_combo.currentText()
        std = self.standard_combo.currentText()
        profiles = get_profiles(ptype, std)

        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for p in profiles:
            self.profile_combo.addItem(p.designation, p)
        self.profile_combo.blockSignals(False)
        self._on_profile_changed()

    def _on_profile_changed(self):
        p_data = self.profile_combo.currentData()
        if p_data:
            self.mass_m_spin.setValue(p_data.mass_per_meter)
            self.desc_label.setText(p_data.description or "—")
        else:
            self.desc_label.setText("—")
        self._recalculate()

    def _on_unit_toggled(self):
        # Convert length between m and mm for convenience
        val = self.length_spin.value()
        self.length_spin.blockSignals(True)
        if self.unit_mm_radio.isChecked():
            # was m, now mm
            self.length_spin.setValue(val * 1000.0)
            self.length_spin.setDecimals(1)
            self.length_spin.setSingleStep(100.0)
        else:
            # was mm, now m
            self.length_spin.setValue(val / 1000.0)
            self.length_spin.setDecimals(3)
            self.length_spin.setSingleStep(0.5)
        self.length_spin.blockSignals(False)
        self._recalculate()

    def _recalculate(self):
        ptype = self.type_combo.currentText()
        qty = self.qty_spin.value()

        if "Пластина" in ptype or "Лист" in ptype:
            l_mm = self.plate_len_spin.value()
            w_mm = self.plate_width_spin.value()
            t_mm = self.plate_thick_spin.value()
            vol, single_kg, total_kg = calculate_plate_mass(l_mm, w_mm, t_mm, STEEL_DENSITY_KG_M3, qty)
            self._calculated_single_kg = single_kg
            self._calculated_total_kg = total_kg
        else:
            mass_m = self.mass_m_spin.value()
            raw_len = self.length_spin.value()
            len_m = raw_len / 1000.0 if self.unit_mm_radio.isChecked() else raw_len
            single_kg, total_kg = calculate_profile_mass(mass_m, len_m, qty)
            self._calculated_single_kg = single_kg
            self._calculated_total_kg = total_kg

        self.res_single_label.setText(f"{self._calculated_single_kg:,.3f} кг")
        self.res_total_label.setText(f"{self._calculated_total_kg:,.3f} кг")
        tonnes = self._calculated_total_kg / 1000.0
        self.res_tonnes_label.setText(f"({tonnes:,.4f} т)")

    def _copy_kg(self):
        QApplication.clipboard().setText(f"{self._calculated_total_kg:.3f}")

    def _copy_t(self):
        tonnes = self._calculated_total_kg / 1000.0
        QApplication.clipboard().setText(f"{tonnes:.4f}")

    def set_preset(self, profile_name: str, length_m: Optional[float] = None):
        """Allows pre-populating calculator from table element selection."""
        # Search profile across types
        clean_name = profile_name.strip()
        for t_idx in range(self.type_combo.count()):
            self.type_combo.setCurrentIndex(t_idx)
            for p_idx in range(self.profile_combo.count()):
                if self.profile_combo.itemText(p_idx).lower() in clean_name.lower():
                    self.profile_combo.setCurrentIndex(p_idx)
                    if length_m:
                        if self.unit_mm_radio.isChecked():
                            self.length_spin.setValue(length_m * 1000.0)
                        else:
                            self.length_spin.setValue(length_m)
                    return
