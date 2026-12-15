"""
Modern UI Themes and Stylesheets for IFC Parser (v1.5).
Faithfully adopts the restrained, professional dark & light palette from IFC Coordinator,
featuring graphite/slate backgrounds with crisp emerald green accents (#10B981 / #059669)
and zero emojis/pictograms.
"""

DARK_THEME = """
/* Global Window & Typography */
QWidget {
    background-color: #111820;
    color: #E2E8F0;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    font-size: 13px;
}

/* Main Cards & Containers */
QFrame#card, QWidget#card {
    background-color: #162028;
    border: 1px solid #22303C;
    border-radius: 6px;
}

/* File Drop Zone with Emerald Dashed Border */
QFrame#dropZone {
    background-color: #141E26;
    border: 1px dashed #10B981;
    border-radius: 6px;
}

QFrame#dropZone:hover {
    border-color: #34D399;
    background-color: #16222B;
}

/* Headers & Labels */
QLabel#headerTitle {
    font-size: 17px;
    font-weight: 800;
    color: #10B981;
    letter-spacing: 0.5px;
}

QLabel#subtitle {
    color: #8A9BA8;
    font-size: 11px;
}

QLabel#sectionTitle {
    font-size: 13px;
    font-weight: 700;
    color: #10B981;
}

QLabel#kpiTitle {
    color: #8A9BA8;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QLabel#kpiValue {
    font-size: 20px;
    font-weight: bold;
    color: #FFFFFF;
}

QLabel#kpiBadgePositive {
    background-color: rgba(16, 185, 129, 0.15);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#kpiBadgeNegative {
    background-color: rgba(239, 68, 68, 0.15);
    color: #F87171;
    border: 1px solid rgba(239, 68, 68, 0.35);
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#kpiBadgeNeutral {
    background-color: rgba(16, 185, 129, 0.10);
    color: #10B981;
    border: 1px solid rgba(16, 185, 129, 0.25);
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#configLabel {
    font-weight: 600;
    color: #94A3B8;
}

QLabel#dropPrompt {
    font-size: 13px;
    font-weight: 600;
    color: #E2E8F0;
}

QLabel#dropSubtitle {
    font-size: 11px;
    color: #8A9BA8;
}

QLabel#dropFileName {
    font-size: 13px;
    font-weight: bold;
    color: #10B981;
}

QLabel#dropFileDetails {
    font-size: 11px;
    color: #8A9BA8;
}

/* Calculator Dialog Styles (Dark Theme) */
QLabel#calcHeaderTitle {
    font-size: 16px;
    font-weight: bold;
    color: #10B981;
}

QLabel#calcSubtitle {
    font-size: 11px;
    color: #8A9BA8;
}

QLabel#calcDesc {
    font-size: 11px;
    color: #94A3B8;
    font-style: italic;
}

QFrame#calcResultCard {
    border: 1px solid #10B981;
    background-color: rgba(16, 185, 129, 0.08);
    border-radius: 6px;
}

QLabel#calcResultTitle {
    font-size: 11px;
    font-weight: bold;
    color: #10B981;
    letter-spacing: 0.5px;
}

QLabel#calcSingleValue {
    font-size: 15px;
    font-weight: bold;
    color: #F8FAFC;
}

QLabel#calcTotalValue {
    font-size: 18px;
    font-weight: bold;
    color: #10B981;
}

QLabel#calcTonnesValue {
    font-size: 13px;
    color: #94A3B8;
}

QRadioButton {
    color: #E2E8F0;
    spacing: 6px;
}

QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 7px;
    border: 1px solid #3A5064;
    background-color: #162028;
}

QRadioButton::indicator:checked {
    border: 4px solid #10B981;
    background-color: #10B981;
}

/* Buttons */
QPushButton {
    background-color: #1C2833;
    color: #E2E8F0;
    border: 1px solid #2A3C4C;
    border-radius: 4px;
    padding: 6px 14px;
    font-weight: 600;
    font-size: 12px;
}

QPushButton:hover {
    background-color: #263745;
    border-color: #3A5064;
    color: #FFFFFF;
}

QPushButton:pressed {
    background-color: #16222B;
}

QPushButton:disabled {
    background-color: #161F26;
    color: #556677;
    border-color: #1E2B35;
}

QPushButton#primaryBtn {
    background-color: #132D28;
    color: #34D399;
    border: 1px solid #10B981;
}

QPushButton#primaryBtn:hover {
    background-color: #10B981;
    color: #FFFFFF;
}

QPushButton#primaryBtn:pressed {
    background-color: #059669;
}

QPushButton#secondaryBtn {
    background-color: #1C2833;
    color: #E2E8F0;
    border: 1px solid #2A3C4C;
}

QPushButton#secondaryBtn:hover {
    background-color: #263745;
    border-color: #3A5064;
}

QPushButton#successBtn {
    background-color: #132D28;
    color: #34D399;
    border: 1px solid #10B981;
}

QPushButton#successBtn:hover {
    background-color: #10B981;
    color: #FFFFFF;
}

QPushButton#themeToggleBtn {
    background-color: #1C2833;
    color: #E2E8F0;
    border: 1px solid #2A3C4C;
    border-radius: 4px;
    padding: 6px 14px;
}

QPushButton#themeToggleBtn:hover {
    background-color: #263745;
    border-color: #3A5064;
}

/* Inputs & Combos */
QLineEdit, QDoubleSpinBox, QSpinBox {
    background-color: #10171E;
    color: #E2E8F0;
    border: 1px solid #263744;
    border-radius: 4px;
    padding: 6px 10px;
    selection-background-color: #10B981;
}

QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border-color: #10B981;
}

QComboBox {
    background-color: #10171E;
    color: #E2E8F0;
    border: 1px solid #263744;
    border-radius: 4px;
    padding: 5px 10px;
    min-width: 140px;
}

QComboBox:focus, QComboBox:on {
    border-color: #10B981;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 22px;
    border-left: none;
}

QComboBox QAbstractItemView {
    background-color: #162028;
    color: #E2E8F0;
    border: 1px solid #22303C;
    selection-background-color: #1C3B38;
    selection-color: #34D399;
    outline: none;
    padding: 4px;
}

/* Tables & Trees */
QTableView, QTableWidget {
    background-color: #131C24;
    gridline-color: #1C2834;
    border: 1px solid #22303C;
    border-radius: 6px;
    selection-background-color: #1C3B38;
    selection-color: #E2E8F0;
    outline: none;
}

QTableView::item, QTableWidget::item {
    padding: 5px 8px;
    border-bottom: 1px solid #1A242E;
}

QTableView::item:selected, QTableWidget::item:selected {
    background-color: #1C3B38;
}

QTableView::item:hover:!selected, QTableWidget::item:hover:!selected {
    background-color: #192530;
}

QHeaderView::section {
    background-color: #19242E;
    color: #8A9BA8;
    padding: 7px 10px;
    font-weight: 600;
    font-size: 12px;
    border: none;
    border-right: 1px solid #22303C;
    border-bottom: 1px solid #22303C;
}

QTreeWidget, QListWidget {
    background-color: #131C24;
    border: 1px solid #22303C;
    border-radius: 6px;
    color: #E2E8F0;
    outline: none;
    padding: 4px;
}

QTreeWidget::item, QListWidget::item {
    padding: 5px 6px;
    border-radius: 4px;
}

QTreeWidget::item:hover, QListWidget::item:hover {
    background-color: #192530;
}

QTreeWidget::item:selected, QListWidget::item:selected {
    background-color: #1C3B38;
    color: #34D399;
}

/* Tabs */
QTabWidget::pane {
    border: 1px solid #22303C;
    background-color: #162028;
    border-radius: 6px;
    top: -1px;
}

QTabBar::tab {
    background-color: #111820;
    color: #8A9BA8;
    padding: 8px 18px;
    font-weight: 600;
    font-size: 12px;
    border: none;
    border-bottom: 2px solid transparent;
}

QTabBar::tab:hover {
    color: #E2E8F0;
}

QTabBar::tab:selected {
    color: #10B981;
    border-bottom: 2px solid #10B981;
    background-color: #162028;
}

/* Progress Bar */
QProgressBar {
    background-color: #10171E;
    border: 1px solid #263744;
    border-radius: 4px;
    text-align: center;
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 600;
    height: 12px;
}

QProgressBar::chunk {
    background-color: #10B981;
    border-radius: 3px;
}

/* Splitter */
QSplitter::handle {
    background-color: #1B2631;
    width: 4px;
}

QSplitter::handle:hover {
    background-color: #10B981;
}

/* Status Bar */
QStatusBar {
    background-color: #111820;
    color: #8A9BA8;
    font-size: 11px;
    border-top: 1px solid #1E2B36;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #111820;
    width: 8px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #243442;
    min-height: 20px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #34485A;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: #111820;
    height: 8px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: #243442;
    min-width: 20px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal:hover {
    background: #34485A;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""

LIGHT_THEME = """
/* Global Window & Typography */
QWidget {
    background-color: #EEF2F6;
    color: #0F172A;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    font-size: 13px;
}

/* Main Cards & Containers */
QFrame#card, QWidget#card {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
}

/* File Drop Zone with Emerald Dashed Border */
QFrame#dropZone {
    background-color: #FFFFFF;
    border: 1px dashed #059669;
    border-radius: 6px;
}

QFrame#dropZone:hover {
    border-color: #10B981;
    background-color: #F8FAFC;
}

/* Headers & Labels */
QLabel#headerTitle {
    font-size: 17px;
    font-weight: 800;
    color: #059669;
    letter-spacing: 0.5px;
}

QLabel#subtitle {
    color: #64748B;
    font-size: 11px;
}

QLabel#sectionTitle {
    font-size: 13px;
    font-weight: 700;
    color: #059669;
}

QLabel#kpiTitle {
    color: #64748B;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QLabel#kpiValue {
    font-size: 20px;
    font-weight: bold;
    color: #0F172A;
}

QLabel#kpiBadgePositive {
    background-color: rgba(5, 150, 105, 0.12);
    color: #059669;
    border: 1px solid rgba(5, 150, 105, 0.3);
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#kpiBadgeNegative {
    background-color: rgba(239, 68, 68, 0.12);
    color: #DC2626;
    border: 1px solid rgba(239, 68, 68, 0.3);
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#kpiBadgeNeutral {
    background-color: rgba(5, 150, 105, 0.08);
    color: #059669;
    border: 1px solid rgba(5, 150, 105, 0.2);
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: bold;
}

QLabel#configLabel {
    font-weight: 600;
    color: #334155;
}

QLabel#dropPrompt {
    font-size: 13px;
    font-weight: 600;
    color: #0F172A;
}

QLabel#dropSubtitle {
    font-size: 11px;
    color: #475569;
}

QLabel#dropFileName {
    font-size: 13px;
    font-weight: bold;
    color: #059669;
}

QLabel#dropFileDetails {
    font-size: 11px;
    color: #475569;
}

/* Calculator Dialog Styles (Light Theme) */
QLabel#calcHeaderTitle {
    font-size: 16px;
    font-weight: bold;
    color: #059669;
}

QLabel#calcSubtitle {
    font-size: 11px;
    color: #475569;
}

QLabel#calcDesc {
    font-size: 11px;
    color: #334155;
    font-style: italic;
}

QFrame#calcResultCard {
    border: 1px solid #059669;
    background-color: rgba(5, 150, 105, 0.08);
    border-radius: 6px;
}

QLabel#calcResultTitle {
    font-size: 11px;
    font-weight: bold;
    color: #059669;
    letter-spacing: 0.5px;
}

QLabel#calcSingleValue {
    font-size: 15px;
    font-weight: bold;
    color: #0F172A;
}

QLabel#calcTotalValue {
    font-size: 18px;
    font-weight: bold;
    color: #059669;
}

QLabel#calcTonnesValue {
    font-size: 13px;
    color: #334155;
}

QRadioButton {
    color: #0F172A;
    spacing: 6px;
    font-weight: 500;
}

QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 7px;
    border: 1px solid #94A3B8;
    background-color: #FFFFFF;
}

QRadioButton::indicator:checked {
    border: 4px solid #059669;
    background-color: #059669;
}

/* Buttons */
QPushButton {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 6px 14px;
    font-weight: 600;
    font-size: 12px;
}

QPushButton:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}

QPushButton:pressed {
    background-color: #E2E8F0;
}

QPushButton:disabled {
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}

QPushButton#primaryBtn {
    background-color: #059669;
    color: #FFFFFF;
    border: 1px solid #047857;
}

QPushButton#primaryBtn:hover {
    background-color: #047857;
}

QPushButton#primaryBtn:pressed {
    background-color: #065F46;
}

QPushButton#secondaryBtn {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
}

QPushButton#secondaryBtn:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}

QPushButton#successBtn {
    background-color: #059669;
    color: #FFFFFF;
    border: 1px solid #047857;
}

QPushButton#successBtn:hover {
    background-color: #047857;
}

QPushButton#themeToggleBtn {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 6px 14px;
}

QPushButton#themeToggleBtn:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}

/* Inputs & Combos */
QLineEdit, QDoubleSpinBox, QSpinBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 6px 10px;
    selection-background-color: #059669;
}

QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border-color: #059669;
}

QComboBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 5px 10px;
    min-width: 140px;
}

QComboBox:focus, QComboBox:on {
    border-color: #059669;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 22px;
    border-left: none;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    selection-background-color: #ECFDF5;
    selection-color: #059669;
    outline: none;
    padding: 4px;
}

/* Tables & Trees */
QTableView, QTableWidget {
    background-color: #FFFFFF;
    gridline-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    selection-background-color: #ECFDF5;
    selection-color: #065F46;
    outline: none;
}

QTableView::item, QTableWidget::item {
    padding: 5px 8px;
    border-bottom: 1px solid #F1F5F9;
}

QTableView::item:selected, QTableWidget::item:selected {
    background-color: #ECFDF5;
    color: #065F46;
}

QTableView::item:hover:!selected, QTableWidget::item:hover:!selected {
    background-color: #F8FAFC;
}

QHeaderView::section {
    background-color: #F8FAFC;
    color: #475569;
    padding: 7px 10px;
    font-weight: 600;
    font-size: 12px;
    border: none;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #CBD5E1;
}

QTreeWidget, QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    color: #0F172A;
    outline: none;
    padding: 4px;
}

QTreeWidget::item, QListWidget::item {
    padding: 5px 6px;
    border-radius: 4px;
}

QTreeWidget::item:hover, QListWidget::item:hover {
    background-color: #F8FAFC;
}

QTreeWidget::item:selected, QListWidget::item:selected {
    background-color: #ECFDF5;
    color: #059669;
}

/* Tabs */
QTabWidget::pane {
    border: 1px solid #CBD5E1;
    background-color: #FFFFFF;
    border-radius: 6px;
    top: -1px;
}

QTabBar::tab {
    background-color: #EEF2F6;
    color: #64748B;
    padding: 8px 18px;
    font-weight: 600;
    font-size: 12px;
    border: none;
    border-bottom: 2px solid transparent;
}

QTabBar::tab:hover {
    color: #0F172A;
}

QTabBar::tab:selected {
    color: #059669;
    border-bottom: 2px solid #059669;
    background-color: #FFFFFF;
}

/* Progress Bar */
QProgressBar {
    background-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    text-align: center;
    color: #0F172A;
    font-size: 11px;
    font-weight: 600;
    height: 12px;
}

QProgressBar::chunk {
    background-color: #059669;
    border-radius: 3px;
}

/* Splitter */
QSplitter::handle {
    background-color: #CBD5E1;
    width: 4px;
}

QSplitter::handle:hover {
    background-color: #059669;
}

/* Status Bar */
QStatusBar {
    background-color: #EEF2F6;
    color: #64748B;
    font-size: 11px;
    border-top: 1px solid #CBD5E1;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #EEF2F6;
    width: 8px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 20px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: #EEF2F6;
    height: 8px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: #CBD5E1;
    min-width: 20px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal:hover {
    background: #94A3B8;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""
