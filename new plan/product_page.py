"""
product_page.py  —  Evo Aura  •  Products Module
=================================================
PyQt6  |  SQLite  |  Apple / EvoAura design system

Architecture:
  ProductPage (QWidget)
    ├── ProductListWidget  — searchable table
    └── ProductFormWidget  — add/edit form (tabs, section cards)

The Add/Edit overlay fades in as a full-size page over the product list.
A semi-transparent scrim dims the list behind it.
No slide animation — the form opens instantly at full size.
"""

import sys
import sqlite3

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QFrame, QMessageBox, QGridLayout, QComboBox,
    QAbstractItemView, QListWidget, QListWidgetItem, QCheckBox,
    QTabWidget, QScrollArea, QDateEdit, QDoubleSpinBox,
    QSpinBox, QTextEdit, QApplication, QSizePolicy,
    QGraphicsOpacityEffect,
)
from PyQt6.QtGui  import QFont, QColor, QBrush, QPainter, QLinearGradient
from PyQt6.QtCore import (
    Qt, QDate, QRect,
    QTimer, pyqtSignal, QPropertyAnimation,
    QEasingCurve, QVariantAnimation,
)

# ─────────────────────────────────────────────────────────────
#  DESIGN TOKENS  —  mirrors evoaura_app.py  C = dict(...)
# ─────────────────────────────────────────────────────────────
C = dict(
    bg_white      = "#FFFFFF",
    bg_light      = "#F5F5F7",
    bg_panel      = "#F2F2F7",
    bg_card       = "#FAFAFA",

    accent        = "#FA2D48",
    accent_dark   = "#C81F36",
    accent_tint   = "rgba(250,45,72,0.08)",
    accent_tint2  = "rgba(250,45,72,0.10)",
    accent_border = "rgba(250,45,72,0.22)",

    success       = "#27ae60",
    success_dark  = "#1e8449",
    warning       = "#e67e22",
    warning_tint  = "#fff8ee",
    danger_tint   = "#fff0f0",

    text          = "#000000",
    text2         = "#6E6E73",
    text3         = "#A1A1A6",

    input_bg      = "#FFFFFF",
    border        = "#D2D2D7",
    hover_bg      = "#E5E5EA",

    section_hdr   = "#1D1D1F",
    section_icon  = "#FA2D48",
)

# ─────────────────────────────────────────────────────────────
#  GLOBAL FIELD STYLESHEET  (PyQt6-compatible)
# ─────────────────────────────────────────────────────────────
FIELD_SS = f"""
    /* ── Labels: never show a border ─────────────────────────── */
    QLabel {{
        border     : none;
        background : transparent;
    }}

    /* ── Input fields: always show border ────────────────────── */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit {{
        border        : 1.5px solid {C['border']};
        border-radius : 8px;
        padding       : 6px 10px;
        font-size     : 13px;
        background    : {C['input_bg']};
        color         : {C['text']};
        min-height    : 34px;
        selection-background-color : {C['accent']};
        selection-color            : white;
    }}
    QLineEdit:hover, QComboBox:hover, QSpinBox:hover,
    QDoubleSpinBox:hover, QDateEdit:hover, QTextEdit:hover {{
        border : 1.5px solid #AEAEB2;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus,
    QDoubleSpinBox:focus, QDateEdit:focus, QTextEdit:focus {{
        border     : 2px solid {C['accent']};
        background : #FFF8F9;
    }}
    QLineEdit:read-only {{
        background : {C['bg_light']};
        color      : {C['text3']};
        border     : 1.5px solid {C['border']};
    }}

    /* ── ComboBox dropdown ───────────────────────────────────── */
    QComboBox::drop-down {{ border:none; width:24px; }}
    QComboBox::down-arrow {{
        image        : none;
        border-left  : 5px solid transparent;
        border-right : 5px solid transparent;
        border-top   : 6px solid {C['text3']};
        margin-right : 6px;
    }}
    QComboBox QAbstractItemView {{
        background                 : {C['bg_white']};
        color                      : {C['text']};
        selection-background-color : {C['accent_tint2']};
        selection-color            : {C['text']};
        border                     : 1px solid {C['border']};
        border-radius              : 8px;
        padding                    : 4px;
        outline                    : none;
    }}
    QComboBox QAbstractItemView::item {{
        color      : {C['text']};
        background : {C['bg_white']};
        min-height : 28px;
        padding    : 4px 10px;
    }}
    QComboBox QAbstractItemView::item:hover    {{ background:{C['hover_bg']}; }}
    QComboBox QAbstractItemView::item:selected {{ background:{C['accent_tint2']}; color:{C['text']}; }}

    /* ── DateEdit calendar button ────────────────────────────── */
    QDateEdit::drop-down {{ border:none; width:24px; }}
    QDateEdit::down-arrow {{
        image        : none;
        border-left  : 5px solid transparent;
        border-right : 5px solid transparent;
        border-top   : 6px solid {C['text3']};
        margin-right : 6px;
    }}

    /* ── Checkbox: border on indicator only ─────────────────── */
    QCheckBox {{
        font-size  : 13px;
        color      : {C['text']};
        border     : none;
        background : transparent;
    }}
    QCheckBox::indicator {{
        width         : 17px;
        height        : 17px;
        border-radius : 4px;
        border        : 1.5px solid {C['border']};
        background    : {C['bg_white']};
    }}
    QCheckBox::indicator:hover {{
        border : 1.5px solid {C['accent']};
    }}
    QCheckBox::indicator:checked {{
        background   : {C['accent']};
        border-color : {C['accent']};
    }}
    QCheckBox::indicator:checked:hover {{
        background   : {C['accent_dark']};
        border-color : {C['accent_dark']};
    }}

    /* ── SpinBox step buttons ────────────────────────────────── */
    QSpinBox::up-button, QDoubleSpinBox::up-button,
    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        width : 18px; border : none; background : {C['bg_light']};
    }}
    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
        border-left : 4px solid transparent;
        border-right: 4px solid transparent;
        border-bottom: 5px solid {C['text3']};
    }}
    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
        border-left : 4px solid transparent;
        border-right: 4px solid transparent;
        border-top  : 5px solid {C['text3']};
    }}

    /* ── Calendar widget — fully white, zero dark chrome ─────── */
    QCalendarWidget {{
        background    : {C['bg_white']};
        color         : {C['text']};
        border        : 1.5px solid {C['border']};
        border-radius : 10px;
    }}
    QCalendarWidget * {{
        background : {C['bg_white']};
        color      : {C['text']};
    }}
    QCalendarWidget QWidget {{
        background                 : {C['bg_white']};
        color                      : {C['text']};
        alternate-background-color : {C['bg_light']};
    }}
    QCalendarWidget QAbstractItemView {{
        background                 : {C['bg_white']};
        color                      : {C['text']};
        selection-background-color : {C['accent']};
        selection-color            : white;
        outline                    : none;
    }}
    QCalendarWidget QAbstractItemView:enabled  {{ background:{C['bg_white']}; color:{C['text']}; }}
    QCalendarWidget QAbstractItemView:disabled {{ background:{C['bg_white']}; color:{C['text3']}; }}
    QCalendarWidget QTableView {{
        background                 : {C['bg_white']};
        color                      : {C['text']};
        gridline-color             : {C['border']};
        selection-background-color : {C['accent']};
        selection-color            : white;
    }}
    QCalendarWidget QToolButton {{
        background    : {C['bg_white']};
        color         : {C['text']};
        border        : none;
        border-radius : 6px;
        padding       : 4px 8px;
        font-size     : 13px;
        font-weight   : 600;
    }}
    QCalendarWidget QToolButton:hover           {{ background:{C['hover_bg']}; color:{C['text']}; }}
    QCalendarWidget QToolButton::menu-indicator {{ image:none; }}
    QCalendarWidget QMenu {{
        background    : {C['bg_white']};
        color         : {C['text']};
        border        : 1px solid {C['border']};
        border-radius : 8px;
    }}
    QCalendarWidget QMenu::item {{
        background : {C['bg_white']};
        color      : {C['text']};
        padding    : 4px 16px;
    }}
    QCalendarWidget QMenu::item:selected {{ background:{C['accent_tint2']}; color:{C['text']}; }}
    QCalendarWidget QSpinBox {{
        background    : {C['bg_white']};
        color         : {C['text']};
        border        : 1px solid {C['border']};
        border-radius : 4px;
    }}
    QCalendarWidget #qt_calendar_navigationbar {{
        background    : {C['bg_white']};
        color         : {C['text']};
        border-bottom : 1px solid {C['border']};
        padding       : 4px;
    }}
    QCalendarWidget #qt_calendar_calendarview {{
        background : {C['bg_white']};
        color      : {C['text']};
    }}
    QCalendarWidget #qt_calendar_prevmonth,
    QCalendarWidget #qt_calendar_nextmonth {{
        background     : {C['bg_white']};
        color          : {C['text']};
        border         : none;
        border-radius  : 6px;
        padding        : 4px;
        qproperty-icon : none;
    }}
    QCalendarWidget #qt_calendar_prevmonth:hover,
    QCalendarWidget #qt_calendar_nextmonth:hover {{ background:{C['hover_bg']}; color:{C['text']}; }}
    QCalendarWidget #qt_calendar_yearedit {{
        background : {C['bg_white']};
        color      : {C['text']};
        border     : 1px solid {C['border']};
        border-radius : 4px;
        min-width  : 50px;
    }}
"""

TAB_SS = f"""
    QTabWidget::pane {{ border:none; background:{C['bg_light']}; }}
    QTabBar::tab {{
        background    : {C['bg_panel']};
        color         : {C['text2']};
        padding       : 9px 18px;
        border-radius : 8px;
        margin-right  : 4px;
        font-size     : 13px;
        font-weight   : 500;
    }}
    QTabBar::tab:selected {{
        background : {C['accent']};
        color      : white;
        font-weight: 700;
    }}
    QTabBar::tab:hover:!selected {{
        background : {C['hover_bg']};
        color      : {C['text']};
    }}
"""


# ─────────────────────────────────────────────────────────────
#  DATABASE
# ─────────────────────────────────────────────────────────────
def init_product_table(db_name):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_code TEXT UNIQUE,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            category TEXT DEFAULT '',
            sub_category TEXT DEFAULT '',
            brand TEXT DEFAULT '',
            manufacturer TEXT DEFAULT '',
            hsn_code TEXT DEFAULT '',
            barcode TEXT DEFAULT '',
            unit TEXT DEFAULT '',
            pack_size INTEGER DEFAULT 1,
            meter TEXT DEFAULT '',
            purchase_price REAL DEFAULT 0,
            selling_price REAL DEFAULT 0,
            wholesale_price REAL DEFAULT 0,
            min_selling_price REAL DEFAULT 0,
            discount_pct REAL DEFAULT 0,
            tax_inclusive INTEGER DEFAULT 0,
            gst_rate TEXT DEFAULT '0%',
            tax_type TEXT DEFAULT 'CGST+SGST',
            cess_pct REAL DEFAULT 0,
            opening_stock INTEGER DEFAULT 0,
            stock INTEGER DEFAULT 0,
            reorder_level INTEGER DEFAULT 0,
            min_order_qty INTEGER DEFAULT 1,
            max_stock INTEGER DEFAULT 0,
            warehouse TEXT DEFAULT '',
            rack_location TEXT DEFAULT '',
            track_batch INTEGER DEFAULT 0,
            track_expiry INTEGER DEFAULT 0,
            mfg_date TEXT DEFAULT '',
            expiry_date TEXT DEFAULT '',
            expiry_alert_days INTEGER DEFAULT 30,
            is_returnable INTEGER DEFAULT 1,
            allow_neg_stock INTEGER DEFAULT 0,
            supplier_name TEXT DEFAULT '',
            supplier_code TEXT DEFAULT '',
            lead_time_days INTEGER DEFAULT 0,
            last_purchase_price REAL DEFAULT 0,
            weight_kg REAL DEFAULT 0,
            length_cm REAL DEFAULT 0,
            width_cm REAL DEFAULT 0,
            height_cm REAL DEFAULT 0,
            has_variants INTEGER DEFAULT 0,
            variant_type TEXT DEFAULT '',
            internal_notes TEXT DEFAULT '',
            status TEXT DEFAULT 'Active'
        )
    """)
    c.execute("PRAGMA table_info(products)")
    existing = {r[1] for r in c.fetchall()}
    extras = [
        ("description","TEXT DEFAULT ''"),("sub_category","TEXT DEFAULT ''"),
        ("brand","TEXT DEFAULT ''"),("manufacturer","TEXT DEFAULT ''"),
        ("hsn_code","TEXT DEFAULT ''"),("barcode","TEXT DEFAULT ''"),
        ("pack_size","INTEGER DEFAULT 1"),("purchase_price","REAL DEFAULT 0"),
        ("selling_price","REAL DEFAULT 0"),("wholesale_price","REAL DEFAULT 0"),
        ("min_selling_price","REAL DEFAULT 0"),("discount_pct","REAL DEFAULT 0"),
        ("tax_inclusive","INTEGER DEFAULT 0"),("gst_rate","TEXT DEFAULT '0%'"),
        ("tax_type","TEXT DEFAULT 'CGST+SGST'"),("cess_pct","REAL DEFAULT 0"),
        ("opening_stock","INTEGER DEFAULT 0"),("reorder_level","INTEGER DEFAULT 0"),
        ("min_order_qty","INTEGER DEFAULT 1"),("max_stock","INTEGER DEFAULT 0"),
        ("warehouse","TEXT DEFAULT ''"),("rack_location","TEXT DEFAULT ''"),
        ("track_batch","INTEGER DEFAULT 0"),("track_expiry","INTEGER DEFAULT 0"),
        ("mfg_date","TEXT DEFAULT ''"),("expiry_date","TEXT DEFAULT ''"),
        ("expiry_alert_days","INTEGER DEFAULT 30"),("is_returnable","INTEGER DEFAULT 1"),
        ("allow_neg_stock","INTEGER DEFAULT 0"),("supplier_name","TEXT DEFAULT ''"),
        ("supplier_code","TEXT DEFAULT ''"),("lead_time_days","INTEGER DEFAULT 0"),
        ("last_purchase_price","REAL DEFAULT 0"),("weight_kg","REAL DEFAULT 0"),
        ("length_cm","REAL DEFAULT 0"),("width_cm","REAL DEFAULT 0"),
        ("height_cm","REAL DEFAULT 0"),("has_variants","INTEGER DEFAULT 0"),
        ("variant_type","TEXT DEFAULT ''"),("internal_notes","TEXT DEFAULT ''"),
    ]
    for col, defn in extras:
        if col not in existing:
            c.execute(f"ALTER TABLE products ADD COLUMN {col} {defn}")
    conn.commit()
    conn.close()


def get_all_products(db_name):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("""
        SELECT item_code, name, category, unit, meter,
               selling_price, stock, status, hsn_code, gst_rate
        FROM products ORDER BY item_code
    """)
    rows = c.fetchall()
    conn.close()
    return rows


def search_products(db_name, query):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("""
        SELECT item_code, name, category, unit, meter,
               selling_price, stock, status, hsn_code, gst_rate
        FROM products WHERE item_code LIKE ? OR name LIKE ?
        ORDER BY item_code
    """, (f"%{query}%", f"%{query}%"))
    rows = c.fetchall()
    conn.close()
    return rows


def search_suggestions(db_name, query):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("""
        SELECT item_code, name FROM products
        WHERE item_code LIKE ? OR name LIKE ? LIMIT 10
    """, (f"%{query}%", f"%{query}%"))
    rows = c.fetchall()
    conn.close()
    return rows


def get_next_item_code(db_name):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM products")
    count = c.fetchone()[0]
    conn.close()
    return f"P{str(count + 1).zfill(5)}"


def get_product_full(db_name, item_code):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE item_code=?", (item_code,))
    row = c.fetchone()
    col_names = [d[0] for d in c.description]
    conn.close()
    return dict(zip(col_names, row)) if row else None


def save_product(db_name, data: dict):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    try:
        cols = ", ".join(data.keys())
        ph   = ", ".join(["?"] * len(data))
        c.execute(f"INSERT INTO products ({cols}) VALUES ({ph})", list(data.values()))
        conn.commit()
        return True
    except Exception as e:
        print("Save error:", e)
        return False
    finally:
        conn.close()


def update_product(db_name, item_code, data: dict):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    set_cl = ", ".join([f"{k}=?" for k in data.keys()])
    c.execute(f"UPDATE products SET {set_cl} WHERE item_code=?",
              list(data.values()) + [item_code])
    conn.commit()
    conn.close()


def delete_product(db_name, item_code):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE item_code=?", (item_code,))
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────────────────────
#  UI HELPERS
# ─────────────────────────────────────────────────────────────

def _F(sz=13, bold=False) -> QFont:
    f = QFont("SF Pro Text", sz)
    if bold: f.setWeight(QFont.Weight.Bold)
    return f

def _gap(h: int) -> QWidget:
    w = QWidget(); w.setFixedHeight(h)
    w.setStyleSheet("background:transparent;")
    return w


def make_section(title: str, icon: str = "") -> tuple:
    """Returns (QFrame, QGridLayout) — Apple card style."""
    frame = QFrame()
    frame.setStyleSheet(f"""
        QFrame {{
            background    : {C['bg_white']};
            border        : 1px solid {C['border']};
            border-radius : 12px;
        }}
    """)
    outer = QVBoxLayout(frame)
    outer.setContentsMargins(20, 14, 20, 18)
    outer.setSpacing(10)

    hdr = QHBoxLayout(); hdr.setSpacing(6)
    if icon:
        ico = QLabel(icon)
        ico.setStyleSheet(f"font-size:15px;color:{C['section_icon']};background:transparent;border:none;")
        hdr.addWidget(ico)
    lbl = QLabel(title)
    lbl.setFont(_F(13, bold=True))
    lbl.setStyleSheet(f"color:{C['section_hdr']};background:transparent;border:none;")
    hdr.addWidget(lbl); hdr.addStretch()
    outer.addLayout(hdr)

    sep = QFrame()
    sep.setFrameShape(QFrame.Shape.HLine)
    sep.setStyleSheet(f"background:{C['border']};border:none;max-height:1px;")
    outer.addWidget(sep)

    grid = QGridLayout()
    grid.setSpacing(8)
    grid.setColumnMinimumWidth(0, 130)
    grid.setColumnMinimumWidth(1, 160)
    grid.setColumnMinimumWidth(2, 130)
    grid.setColumnMinimumWidth(3, 160)
    outer.addLayout(grid)
    return frame, grid


def add_field(grid, row, col, label, widget, required=False, hint="", span=1):
    lbl = QLabel(label)
    lbl.setFont(_F(12))
    lbl.setStyleSheet(f"color:{C['text2']};background:transparent;font-weight:500;border:none;")
    if required:
        lbl.setText(label + "  <span style='color:" + C['accent'] + "'>*</span>")
        lbl.setTextFormat(Qt.TextFormat.RichText)
    grid.addWidget(lbl, row, col)
    col_span = 1 + (span - 1) * 2
    grid.addWidget(widget, row, col + 1, 1, col_span)
    if hint:
        h = QLabel(hint)
        h.setFont(_F(10))
        h.setStyleSheet(f"color:{C['text3']};background:transparent;margin-top:1px;border:none;")
        grid.addWidget(h, row + 1, col + 1, 1, col_span)


# ─────────────────────────────────────────────────────────────
#  GRADIENT BUTTON
# ─────────────────────────────────────────────────────────────
class _GBtn(QPushButton):
    _G = {
        "primary":   (C["accent"],   C["accent_dark"]),
        "ghost":     ("transparent", "transparent"),
        "success":   (C["success"],  C["success_dark"]),
    }

    def __init__(self, text, v="primary", parent=None):
        super().__init__(text, parent)
        c1, c2 = self._G.get(v, self._G["primary"])
        if v == "ghost":
            self.setStyleSheet(f"""
                QPushButton {{
                    background    : transparent;
                    color         : {C['text2']};
                    border        : 1.5px solid {C['border']};
                    border-radius : 10px;
                    font-size     : 13px;
                    font-weight   : 600;
                    padding       : 9px 20px;
                }}
                QPushButton:hover {{
                    background : {C['hover_bg']};
                    color      : {C['text']};
                }}
                QPushButton:pressed {{ opacity:0.8; }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background    : qlineargradient(
                        x1:0,y1:0,x2:1,y2:0,stop:0 {c1},stop:1 {c2});
                    border        : none;
                    border-radius : 10px;
                    color         : white;
                    font-size     : 13px;
                    font-weight   : 700;
                    padding       : 9px 22px;
                    letter-spacing: 0.3px;
                }}
                QPushButton:hover {{
                    background : qlineargradient(
                        x1:0,y1:0,x2:1,y2:0,stop:0 {c2},stop:1 {c1});
                }}
                QPushButton:pressed {{ opacity:0.8; }}
                QPushButton:disabled {{
                    background : {C['border']};
                    color      : {C['text3']};
                }}
            """)
        self.setFont(_F(13, bold=True))
        self.setCursor(Qt.CursorShape.PointingHandCursor)


# ─────────────────────────────────────────────────────────────
#  OVERLAY PANEL  (full-size, fades in over the list with scrim)
# ─────────────────────────────────────────────────────────────
class _SlidePanel(QWidget):
    """
    Full-size Add/Edit Product overlay.
    - Opens as a complete new page over the product list
    - Semi-transparent scrim dims the list behind it
    - Fades in/out smoothly — no slide, no navigation swap
    """
    closed = pyqtSignal()

    _DURATION = 220   # fade duration ms

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self._open = False

        # ── Scrim (dimmed backdrop over the list) ─────────────
        self._scrim = QWidget(parent)
        self._scrim.setStyleSheet("background:rgba(0,0,0,180);")
        self._scrim.hide()

        # ── Panel (the full form) ─────────────────────────────
        self.setStyleSheet(f"background:{C['bg_light']};")
        self.hide()
        self.resize_to_parent()

    # ── Geometry ──────────────────────────────────────────────
    def resize_to_parent(self):
        p = self.parent()
        if not p: return
        self.setGeometry(0, 0, p.width(), p.height())
        self._scrim.setGeometry(0, 0, p.width(), p.height())

    # ── Open: scrim fade-in then panel appears ─────────────────
    def slide_in(self):
        if self._open: return
        self._open = True
        self.resize_to_parent()

        # Layer order: scrim below panel
        self._scrim.show(); self._scrim.raise_()
        self.show(); self.raise_()

        # Fade in the panel
        eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setDuration(self._DURATION)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

        # Fade in the scrim
        seff = QGraphicsOpacityEffect(self._scrim)
        self._scrim.setGraphicsEffect(seff)
        sanim = QPropertyAnimation(seff, b"opacity", self)
        sanim.setStartValue(0.0)
        sanim.setEndValue(1.0)
        sanim.setDuration(self._DURATION)
        sanim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    # ── Close: panel fades out then hides ─────────────────────
    def slide_out(self):
        if not self._open: return
        self._open = False

        eff = self.graphicsEffect()
        if not isinstance(eff, QGraphicsOpacityEffect):
            eff = QGraphicsOpacityEffect(self)
            self.setGraphicsEffect(eff)

        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setDuration(self._DURATION)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.finished.connect(self._on_closed)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

        seff = self._scrim.graphicsEffect()
        if isinstance(seff, QGraphicsOpacityEffect):
            sa = QPropertyAnimation(seff, b"opacity", self)
            sa.setStartValue(1.0); sa.setEndValue(0.0)
            sa.setDuration(self._DURATION)
            sa.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def _on_closed(self):
        self.hide()
        self._scrim.hide()
        self.closed.emit()

    def is_open(self): return self._open


# ─────────────────────────────────────────────────────────────
#  PRODUCT FORM WIDGET  (lives inside the slide panel)
# ─────────────────────────────────────────────────────────────
class ProductFormWidget(QWidget):

    saved  = pyqtSignal(str)   # emits item_code
    cancel = pyqtSignal()

    def __init__(self, db_name, parent=None):
        super().__init__(parent)
        self.db_name   = db_name
        self.edit_code = None
        self.prod      = {}

        self.setStyleSheet(f"background:{C['bg_light']};" + FIELD_SS)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top bar ───────────────────────────────────────────
        top = QFrame()
        top.setFixedHeight(58)
        top.setStyleSheet(
            f"background:{C['bg_white']};border-bottom:1px solid {C['border']};")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(16, 0, 16, 0); tl.setSpacing(12)

        self._btn_back = _GBtn("← Back", "ghost")
        self._btn_back.setFixedSize(90, 36)
        self._btn_back.clicked.connect(self.cancel.emit)

        self._title_lbl = QLabel("Add Product")
        self._title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_lbl.setFont(_F(15, bold=True))
        self._title_lbl.setStyleSheet(f"color:{C['text']};background:transparent;border:none;")

        self._btn_save = _GBtn("💾  Save Product")
        self._btn_save.setFixedHeight(36)
        self._btn_save.setMinimumWidth(150)
        self._btn_save.clicked.connect(self._save)

        tl.addWidget(self._btn_back)
        tl.addStretch()
        tl.addWidget(self._title_lbl)
        tl.addStretch()
        tl.addWidget(self._btn_save)
        root.addWidget(top)

        # ── Tabs ─────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(TAB_SS)
        self._build_tab_basic()
        self._build_tab_pricing()
        self._build_tab_inventory()
        self._build_tab_supplier()
        self._build_tab_extra()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background:transparent;")
        wrap = QWidget(); wrap.setStyleSheet("background:transparent;")
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(20, 16, 20, 16); wl.setSpacing(0)
        wl.addWidget(self.tabs)
        scroll.setWidget(wrap)
        root.addWidget(scroll, 1)

    # ── Tab builders ──────────────────────────────────────────

    def _build_tab_basic(self):
        page = QWidget(); page.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(12)

        sec, grid = make_section("Identification & Basic Info", "🔖")
        self.f_item_code = QLineEdit(); self.f_item_code.setPlaceholderText("e.g. P00001")
        self.f_auto_code = QCheckBox("Auto-generate code")
        self.f_auto_code.stateChanged.connect(self._toggle_code)
        self.f_name    = QLineEdit(); self.f_name.setPlaceholderText("Product / item name")
        self.f_barcode = QLineEdit(); self.f_barcode.setPlaceholderText("EAN / barcode")
        self.f_hsn     = QLineEdit(); self.f_hsn.setPlaceholderText("e.g. 1006")

        r = 0
        add_field(grid, r, 0, "Item code",     self.f_item_code, required=True)
        add_field(grid, r, 2, "Barcode / EAN", self.f_barcode)
        r += 1
        grid.addWidget(self.f_auto_code, r, 1)
        r += 1
        add_field(grid, r, 0, "Product name", self.f_name, required=True, span=2)
        r += 1
        add_field(grid, r, 0, "HSN code", self.f_hsn, hint="Mandatory for GST filing")
        lay.addWidget(sec)

        sec2, grid2 = make_section("Classification", "🗂️")
        self.f_category = QComboBox(); self.f_category.setEditable(True)
        self.f_category.addItems(["","Groceries","Household","Beverages",
            "Stationery","Electronics","Pharma","Clothing","Hardware","Cosmetics"])
        self.f_sub_cat      = QLineEdit(); self.f_sub_cat.setPlaceholderText("e.g. Rice & Grains")
        self.f_brand        = QLineEdit(); self.f_brand.setPlaceholderText("e.g. India Gate")
        self.f_manufacturer = QLineEdit(); self.f_manufacturer.setPlaceholderText("e.g. KRBL Ltd.")
        self.f_unit = QComboBox(); self.f_unit.setEditable(True)
        self.f_unit.addItems(["Pcs","Kg","g","L","ml","Box","Dozen","Bag","Strip","Pack","Nos"])
        self.f_meter    = QLineEdit(); self.f_meter.setPlaceholderText("e.g. 10 Tablets")
        self.f_pack_size = QSpinBox(); self.f_pack_size.setRange(1, 99999)
        self.f_pack_size.setValue(1)

        r2 = 0
        add_field(grid2, r2, 0, "Category",     self.f_category)
        add_field(grid2, r2, 2, "Sub-category", self.f_sub_cat)
        r2 += 1
        add_field(grid2, r2, 0, "Brand",        self.f_brand)
        add_field(grid2, r2, 2, "Manufacturer", self.f_manufacturer)
        r2 += 1
        add_field(grid2, r2, 0, "Unit",         self.f_unit)
        add_field(grid2, r2, 2, "Pack size",    self.f_pack_size)
        r2 += 1
        add_field(grid2, r2, 0, "Display unit", self.f_meter,
                  hint="Shows on invoice (e.g. '5 kg bag')", span=2)
        lay.addWidget(sec2)

        sec3, grid3 = make_section("Description", "📝")
        self.f_desc = QTextEdit(); self.f_desc.setFixedHeight(72)
        self.f_desc.setPlaceholderText("Short product description...")
        _lbl_desc = QLabel("Description")
        _lbl_desc.setStyleSheet(f"color:{C['text2']};background:transparent;font-weight:500;border:none;")
        grid3.addWidget(_lbl_desc, 0, 0)
        grid3.addWidget(self.f_desc, 0, 1, 1, 3)
        lay.addWidget(sec3)
        lay.addStretch()
        self.tabs.addTab(page, "🏷️  Basic Info")

    def _build_tab_pricing(self):
        page = QWidget(); page.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(page); lay.setContentsMargins(0,0,0,0); lay.setSpacing(12)

        def spin():
            s = QDoubleSpinBox(); s.setRange(0, 999999)
            s.setDecimals(2); s.setPrefix("₹ ")
            return s

        sec, grid = make_section("Pricing", "💰")
        self.f_purchase_price    = spin()
        self.f_selling_price     = spin()
        self.f_wholesale_price   = spin()
        self.f_min_selling_price = spin()
        self.f_discount_pct = QDoubleSpinBox()
        self.f_discount_pct.setRange(0, 100); self.f_discount_pct.setDecimals(2)
        self.f_discount_pct.setSuffix(" %")
        self.f_tax_inclusive = QCheckBox("Price includes GST")

        r = 0
        add_field(grid, r, 0, "Purchase price", self.f_purchase_price, required=True)
        add_field(grid, r, 2, "Selling price",  self.f_selling_price,  required=True)
        r += 1
        add_field(grid, r, 0, "Wholesale price",   self.f_wholesale_price)
        add_field(grid, r, 2, "Min selling price", self.f_min_selling_price,
                  hint="Floor — no sale below this")
        r += 1
        add_field(grid, r, 0, "Discount %", self.f_discount_pct)
        grid.addWidget(self.f_tax_inclusive, r, 2, 1, 2)
        lay.addWidget(sec)

        sec2, grid2 = make_section("GST & Tax", "🧾")
        self.f_gst_rate = QComboBox()
        self.f_gst_rate.addItems(["0% — Exempt","5%","12%","18%","28%"])
        self.f_tax_type = QComboBox()
        self.f_tax_type.addItems(["CGST + SGST (local)","IGST (interstate)"])
        self.f_cess_pct = QDoubleSpinBox()
        self.f_cess_pct.setRange(0, 100); self.f_cess_pct.setDecimals(2)
        self.f_cess_pct.setSuffix(" %")

        r2 = 0
        add_field(grid2, r2, 0, "GST rate", self.f_gst_rate, required=True)
        add_field(grid2, r2, 2, "Tax type", self.f_tax_type)
        r2 += 1
        add_field(grid2, r2, 0, "Cess %", self.f_cess_pct, hint="For tobacco, luxury, etc.")
        lay.addWidget(sec2)
        lay.addStretch()
        self.tabs.addTab(page, "💰  Pricing & Tax")

    def _build_tab_inventory(self):
        page = QWidget(); page.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(page); lay.setContentsMargins(0,0,0,0); lay.setSpacing(12)

        sec, grid = make_section("Stock Levels", "📦")
        self.f_opening_stock = QSpinBox(); self.f_opening_stock.setRange(0, 9999999)
        self.f_reorder_level = QSpinBox(); self.f_reorder_level.setRange(0, 9999999)
        self.f_min_order_qty = QSpinBox(); self.f_min_order_qty.setRange(1, 999999)
        self.f_min_order_qty.setValue(1)
        self.f_max_stock = QSpinBox(); self.f_max_stock.setRange(0, 9999999)
        self.f_allow_neg = QCheckBox("Allow negative stock")

        r = 0
        add_field(grid, r, 0, "Opening stock", self.f_opening_stock, required=True)
        add_field(grid, r, 2, "Reorder level",  self.f_reorder_level,
                  hint="Alert when stock falls below")
        r += 1
        add_field(grid, r, 0, "Min order qty", self.f_min_order_qty)
        add_field(grid, r, 2, "Max stock",     self.f_max_stock)
        r += 1
        grid.addWidget(self.f_allow_neg, r, 0, 1, 4)
        lay.addWidget(sec)

        sec2, grid2 = make_section("Storage Location", "🏬")
        self.f_warehouse = QComboBox(); self.f_warehouse.setEditable(True)
        self.f_warehouse.addItems(["Main store","Warehouse A","Warehouse B","Cold storage"])
        self.f_rack = QLineEdit(); self.f_rack.setPlaceholderText("e.g. A3-R2-S4")
        r2 = 0
        add_field(grid2, r2, 0, "Warehouse",    self.f_warehouse)
        add_field(grid2, r2, 2, "Rack / shelf", self.f_rack)
        lay.addWidget(sec2)

        sec3, grid3 = make_section("Batch & Expiry", "📅")
        self.f_track_batch  = QCheckBox("Track batch numbers")
        self.f_track_expiry = QCheckBox("Track expiry dates")
        self.f_mfg_date = QDateEdit(); self.f_mfg_date.setCalendarPopup(True)
        self.f_mfg_date.setDate(QDate.currentDate())
        self.f_mfg_date.setDisplayFormat("dd-MM-yyyy")
        self.f_expiry_date = QDateEdit(); self.f_expiry_date.setCalendarPopup(True)
        self.f_expiry_date.setDate(QDate.currentDate().addYears(1))
        self.f_expiry_date.setDisplayFormat("dd-MM-yyyy")
        self.f_expiry_alert = QSpinBox(); self.f_expiry_alert.setRange(1, 365)
        self.f_expiry_alert.setValue(30); self.f_expiry_alert.setSuffix(" days before")
        self.f_returnable = QCheckBox("Product is returnable")
        self.f_returnable.setChecked(True)

        r3 = 0
        grid3.addWidget(self.f_track_batch,  r3, 0, 1, 2)
        grid3.addWidget(self.f_track_expiry, r3, 2, 1, 2)
        r3 += 1
        add_field(grid3, r3, 0, "Mfg date",    self.f_mfg_date)
        add_field(grid3, r3, 2, "Expiry date", self.f_expiry_date)
        r3 += 1
        add_field(grid3, r3, 0, "Alert before", self.f_expiry_alert,
                  hint="Notify N days before expiry")
        grid3.addWidget(self.f_returnable, r3, 2, 1, 2)
        lay.addWidget(sec3)
        lay.addStretch()
        self.tabs.addTab(page, "📦  Inventory")

    def _build_tab_supplier(self):
        page = QWidget(); page.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(page); lay.setContentsMargins(0,0,0,0); lay.setSpacing(12)

        sec, grid = make_section("Supplier / Vendor Details", "🚚")
        self.f_supplier_name = QComboBox(); self.f_supplier_name.setEditable(True)
        self.f_supplier_name.addItems([
            "","AK Wholesale","Sri Balaji Traders","Ramesh & Co.","Lakshmi Distributors"])
        self.f_supplier_code = QLineEdit()
        self.f_supplier_code.setPlaceholderText("Supplier's SKU")
        self.f_lead_time = QSpinBox(); self.f_lead_time.setRange(0, 365)
        self.f_lead_time.setSuffix(" days")
        self.f_last_purchase = QDoubleSpinBox()
        self.f_last_purchase.setRange(0, 9999999); self.f_last_purchase.setDecimals(2)
        self.f_last_purchase.setPrefix("₹ ")

        r = 0
        add_field(grid, r, 0, "Primary supplier",      self.f_supplier_name)
        add_field(grid, r, 2, "Supplier product code", self.f_supplier_code)
        r += 1
        add_field(grid, r, 0, "Lead time",           self.f_lead_time, hint="Days to restock")
        add_field(grid, r, 2, "Last purchase price", self.f_last_purchase)
        lay.addWidget(sec)
        lay.addStretch()
        self.tabs.addTab(page, "🚚  Supplier")

    def _build_tab_extra(self):
        page = QWidget(); page.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(page); lay.setContentsMargins(0,0,0,0); lay.setSpacing(12)

        sec, grid = make_section("Physical Dimensions", "📐")
        def dspin(suffix):
            s = QDoubleSpinBox(); s.setRange(0, 9999)
            s.setDecimals(3); s.setSuffix(suffix); return s
        self.f_weight = dspin(" kg"); self.f_length = dspin(" cm")
        self.f_width  = dspin(" cm"); self.f_height = dspin(" cm")
        r = 0
        add_field(grid, r, 0, "Weight", self.f_weight)
        add_field(grid, r, 2, "Length", self.f_length)
        r += 1
        add_field(grid, r, 0, "Width",  self.f_width)
        add_field(grid, r, 2, "Height", self.f_height)
        lay.addWidget(sec)

        sec2, grid2 = make_section("Variants", "🔀")
        self.f_has_variants = QCheckBox("This product has variants (size, colour, weight…)")
        self.f_variant_type = QComboBox(); self.f_variant_type.setEditable(True)
        self.f_variant_type.addItems(["Size","Weight","Colour","Flavour","Custom"])
        grid2.addWidget(self.f_has_variants, 0, 0, 1, 4)
        add_field(grid2, 1, 0, "Variant type", self.f_variant_type)
        lay.addWidget(sec2)

        sec3, grid3 = make_section("Status & Flags", "⚙️")
        self.f_status = QComboBox()
        self.f_status.addItems(["Active","Draft","Inactive","Discontinued"])
        self.f_notes = QTextEdit(); self.f_notes.setFixedHeight(70)
        self.f_notes.setPlaceholderText("Internal notes (staff only)...")
        r3 = 0
        add_field(grid3, r3, 0, "Product status", self.f_status, required=True)
        r3 += 1
        _lbl_notes = QLabel("Internal notes")
        _lbl_notes.setStyleSheet(f"color:{C['text2']};background:transparent;font-weight:500;border:none;")
        grid3.addWidget(_lbl_notes, r3, 0)
        grid3.addWidget(self.f_notes, r3, 1, 1, 3)
        lay.addWidget(sec3)
        lay.addStretch()
        self.tabs.addTab(page, "⚙️  Extra")

    # ── Load helpers ──────────────────────────────────────────

    def load_for_add(self):
        self.edit_code = None; self.prod = {}
        self._title_lbl.setText("Add Product")
        self._btn_save.setText("💾  Save Product")
        self._reset_fields()
        self.f_item_code.setReadOnly(False)
        self.f_auto_code.setVisible(True)
        self.f_auto_code.setChecked(False)
        self.tabs.setCurrentIndex(0)

    def load_for_edit(self, item_code):
        self.edit_code = item_code
        self.prod = get_product_full(self.db_name, item_code) or {}
        self._title_lbl.setText(f"Edit — {item_code}")
        self._btn_save.setText("💾  Update Product")
        self._reset_fields()
        self._populate()
        self.f_item_code.setReadOnly(True)
        self.f_auto_code.setVisible(False)
        self.tabs.setCurrentIndex(0)

    def _reset_fields(self):
        for w in self.findChildren(QLineEdit):
            w.setReadOnly(False); w.clear()
        for w in self.findChildren(QTextEdit):  w.clear()
        for w in self.findChildren(QSpinBox):   w.setValue(w.minimum())
        for w in self.findChildren(QDoubleSpinBox): w.setValue(0)
        for w in self.findChildren(QComboBox):  w.setCurrentIndex(0)
        for w in self.findChildren(QCheckBox):  w.setChecked(False)
        self.f_pack_size.setValue(1)
        self.f_min_order_qty.setValue(1)
        self.f_expiry_alert.setValue(30)
        self.f_returnable.setChecked(True)
        self.f_mfg_date.setDate(QDate.currentDate())
        self.f_expiry_date.setDate(QDate.currentDate().addYears(1))

    def _toggle_code(self, state):
        if state:
            self.f_item_code.setText(get_next_item_code(self.db_name))
            self.f_item_code.setReadOnly(True)
        else:
            self.f_item_code.clear(); self.f_item_code.setReadOnly(False)
            self.f_item_code.setFocus()

    def _populate(self):
        p = self.prod
        def sv(w, key, default=""):
            val = p.get(key, default)
            if val is None: val = default
            if isinstance(w, QLineEdit):   w.setText(str(val))
            elif isinstance(w, QComboBox):
                idx = w.findText(str(val))
                if idx >= 0: w.setCurrentIndex(idx)
                else: w.setEditText(str(val))
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
                try: w.setValue(float(val))
                except: pass
            elif isinstance(w, QCheckBox): w.setChecked(bool(val))
            elif isinstance(w, QTextEdit): w.setPlainText(str(val))
            elif isinstance(w, QDateEdit):
                d = QDate.fromString(str(val), "yyyy-MM-dd")
                if d.isValid(): w.setDate(d)

        sv(self.f_item_code,         "item_code")
        sv(self.f_name,              "name")
        sv(self.f_barcode,           "barcode")
        sv(self.f_hsn,               "hsn_code")
        sv(self.f_category,          "category")
        sv(self.f_sub_cat,           "sub_category")
        sv(self.f_brand,             "brand")
        sv(self.f_manufacturer,      "manufacturer")
        sv(self.f_unit,              "unit")
        sv(self.f_pack_size,         "pack_size", 1)
        sv(self.f_meter,             "meter")
        sv(self.f_desc,              "description")
        sv(self.f_purchase_price,    "purchase_price")
        sv(self.f_selling_price,     "selling_price")
        sv(self.f_wholesale_price,   "wholesale_price")
        sv(self.f_min_selling_price, "min_selling_price")
        sv(self.f_discount_pct,      "discount_pct")
        sv(self.f_tax_inclusive,     "tax_inclusive")
        sv(self.f_gst_rate,          "gst_rate")
        sv(self.f_tax_type,          "tax_type")
        sv(self.f_cess_pct,          "cess_pct")
        sv(self.f_opening_stock,     "opening_stock")
        sv(self.f_reorder_level,     "reorder_level")
        sv(self.f_min_order_qty,     "min_order_qty", 1)
        sv(self.f_max_stock,         "max_stock")
        sv(self.f_allow_neg,         "allow_neg_stock")
        sv(self.f_warehouse,         "warehouse")
        sv(self.f_rack,              "rack_location")
        sv(self.f_track_batch,       "track_batch")
        sv(self.f_track_expiry,      "track_expiry")
        sv(self.f_mfg_date,          "mfg_date")
        sv(self.f_expiry_date,       "expiry_date")
        sv(self.f_expiry_alert,      "expiry_alert_days", 30)
        sv(self.f_returnable,        "is_returnable")
        sv(self.f_supplier_name,     "supplier_name")
        sv(self.f_supplier_code,     "supplier_code")
        sv(self.f_lead_time,         "lead_time_days")
        sv(self.f_last_purchase,     "last_purchase_price")
        sv(self.f_weight,            "weight_kg")
        sv(self.f_length,            "length_cm")
        sv(self.f_width,             "width_cm")
        sv(self.f_height,            "height_cm")
        sv(self.f_has_variants,      "has_variants")
        sv(self.f_variant_type,      "variant_type")
        sv(self.f_status,            "status")
        sv(self.f_notes,             "internal_notes")

    def _collect(self) -> dict:
        gst = self.f_gst_rate.currentText().split("%")[0].strip() + "%"
        return {
            "item_code":           self.f_item_code.text().strip(),
            "name":                self.f_name.text().strip(),
            "description":         self.f_desc.toPlainText().strip(),
            "category":            self.f_category.currentText().strip(),
            "sub_category":        self.f_sub_cat.text().strip(),
            "brand":               self.f_brand.text().strip(),
            "manufacturer":        self.f_manufacturer.text().strip(),
            "hsn_code":            self.f_hsn.text().strip(),
            "barcode":             self.f_barcode.text().strip(),
            "unit":                self.f_unit.currentText().strip(),
            "pack_size":           self.f_pack_size.value(),
            "meter":               self.f_meter.text().strip(),
            "purchase_price":      self.f_purchase_price.value(),
            "selling_price":       self.f_selling_price.value(),
            "wholesale_price":     self.f_wholesale_price.value(),
            "min_selling_price":   self.f_min_selling_price.value(),
            "discount_pct":        self.f_discount_pct.value(),
            "tax_inclusive":       int(self.f_tax_inclusive.isChecked()),
            "gst_rate":            gst,
            "tax_type":            self.f_tax_type.currentText(),
            "cess_pct":            self.f_cess_pct.value(),
            "opening_stock":       self.f_opening_stock.value(),
            "stock":               self.f_opening_stock.value(),
            "reorder_level":       self.f_reorder_level.value(),
            "min_order_qty":       self.f_min_order_qty.value(),
            "max_stock":           self.f_max_stock.value(),
            "warehouse":           self.f_warehouse.currentText().strip(),
            "rack_location":       self.f_rack.text().strip(),
            "track_batch":         int(self.f_track_batch.isChecked()),
            "track_expiry":        int(self.f_track_expiry.isChecked()),
            "mfg_date":            self.f_mfg_date.date().toString("yyyy-MM-dd"),
            "expiry_date":         self.f_expiry_date.date().toString("yyyy-MM-dd"),
            "expiry_alert_days":   self.f_expiry_alert.value(),
            "is_returnable":       int(self.f_returnable.isChecked()),
            "allow_neg_stock":     int(self.f_allow_neg.isChecked()),
            "supplier_name":       self.f_supplier_name.currentText().strip(),
            "supplier_code":       self.f_supplier_code.text().strip(),
            "lead_time_days":      self.f_lead_time.value(),
            "last_purchase_price": self.f_last_purchase.value(),
            "weight_kg":           self.f_weight.value(),
            "length_cm":           self.f_length.value(),
            "width_cm":            self.f_width.value(),
            "height_cm":           self.f_height.value(),
            "has_variants":        int(self.f_has_variants.isChecked()),
            "variant_type":        self.f_variant_type.currentText().strip(),
            "internal_notes":      self.f_notes.toPlainText().strip(),
            "status":              self.f_status.currentText(),
        }

    def _save(self):
        data = self._collect()
        if not data["name"]:
            QMessageBox.warning(self, "Validation", "Product name is required.")
            self.tabs.setCurrentIndex(0); self.f_name.setFocus(); return
        if not data["item_code"]:
            QMessageBox.warning(self, "Validation", "Item code is required.")
            self.tabs.setCurrentIndex(0); self.f_item_code.setFocus(); return
        if data["selling_price"] <= 0:
            QMessageBox.warning(self, "Validation", "Selling price must be > 0.")
            self.tabs.setCurrentIndex(1); self.f_selling_price.setFocus(); return

        if self.edit_code:
            d = dict(data); d.pop("item_code", None)
            update_product(self.db_name, self.edit_code, d)
            self.saved.emit(self.edit_code)
        else:
            ok = save_product(self.db_name, data)
            if not ok:
                QMessageBox.critical(self, "Error",
                    "Could not save.\nItem code may already exist.")
                return
            self.saved.emit(data["item_code"])


# ─────────────────────────────────────────────────────────────
#  PRODUCT LIST WIDGET
# ─────────────────────────────────────────────────────────────
class ProductListWidget(QWidget):

    def __init__(self, db_name, parent=None):
        super().__init__(parent)
        self.db_name = db_name

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        self.setStyleSheet(f"background:{C['bg_light']};")

        # ── Top bar ───────────────────────────────────────────
        top = QFrame()
        top.setFixedHeight(58)
        top.setStyleSheet(
            f"background:{C['bg_white']};border-bottom:1px solid {C['border']};")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(20, 0, 20, 0); tl.setSpacing(12)

        title = QLabel("📦  Products")
        title.setFont(_F(16, bold=True))
        title.setStyleSheet(f"color:{C['text']};background:transparent;")
        tl.addWidget(title); tl.addStretch()

        # Stats chips
        self._chip_total = self._stat_chip("0 Products", "📦")
        self._chip_low   = self._stat_chip("0 Low Stock", "⚠️")
        tl.addWidget(self._chip_total)
        tl.addWidget(self._chip_low)
        tl.addSpacing(8)

        self._add_btn = _GBtn("＋  Add Product")
        self._add_btn.setFixedHeight(36)
        self._add_btn.setMinimumWidth(140)
        tl.addWidget(self._add_btn)
        root.addWidget(top)

        # ── Content ───────────────────────────────────────────
        content = QWidget(); content.setStyleSheet(f"background:{C['bg_light']};")
        cl = QVBoxLayout(content)
        cl.setContentsMargins(24, 16, 24, 16); cl.setSpacing(10)

        # Search bar
        sf = QFrame(); sf.setFixedHeight(46)
        sf.setStyleSheet(
            f"QFrame{{background:{C['bg_white']};border:1.5px solid {C['border']};"
            f"border-radius:10px;}}")
        sl = QHBoxLayout(sf); sl.setContentsMargins(12, 0, 12, 0); sl.setSpacing(8)
        ico = QLabel("🔍")
        ico.setStyleSheet("background:transparent;border:none;font-size:15px;")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by item code or product name…")
        self.search_input.setStyleSheet(
            f"border:none;background:transparent;font-size:13px;color:{C['text']};")
        self.search_input.textChanged.connect(self._on_search)
        clr = QPushButton("✕"); clr.setFixedSize(24, 24)
        clr.setCursor(Qt.CursorShape.PointingHandCursor)
        clr.setStyleSheet(
            f"QPushButton{{background:{C['bg_light']};border-radius:12px;"
            f"color:{C['text3']};font-size:11px;border:none;}}"
            f"QPushButton:hover{{background:{C['hover_bg']};}}")
        clr.clicked.connect(self._clear_search)
        sl.addWidget(ico); sl.addWidget(self.search_input); sl.addWidget(clr)
        cl.addWidget(sf)

        # Suggestion list
        self.suggest_list = QListWidget(); self.suggest_list.setFixedHeight(150)
        self.suggest_list.setStyleSheet(f"""
            QListWidget{{
                background:{C['bg_white']};border:1.5px solid {C['border']};
                border-radius:10px;font-size:13px;
            }}
            QListWidget::item{{padding:7px 14px;color:{C['text']};}}
            QListWidget::item:hover{{background:{C['hover_bg']};}}
            QListWidget::item:selected{{background:{C['accent_tint2']};color:{C['text']};}}
        """)
        self.suggest_list.setVisible(False)
        self.suggest_list.itemClicked.connect(self._on_suggestion)
        cl.addWidget(self.suggest_list)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Item Code","Product Name","Category","Unit","GST",
            "Price (₹)","Stock","Reorder","Status","Actions"
        ])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(9, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(9, 100)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background        : {C['bg_white']};
                border            : 1px solid {C['border']};
                border-radius     : 10px;
                gridline-color    : {C['bg_light']};
                font-size         : 13px;
                alternate-background-color : {C['bg_light']};
            }}
            QHeaderView::section {{
                background   : {C['bg_panel']};
                font-weight  : 700;
                padding      : 10px;
                border       : none;
                border-bottom: 2px solid {C['border']};
                color        : {C['text2']};
                font-size    : 12px;
            }}
            QTableWidget::item {{ padding:7px 8px; color:{C['text']}; }}
            QTableWidget::item:selected {{
                background : {C['accent_tint2']};
                color      : {C['text']};
            }}
        """)
        cl.addWidget(self.table)
        root.addWidget(content)

    # ── Stat chip helper ──────────────────────────────────────

    def _stat_chip(self, text, icon) -> QLabel:
        w = QLabel(f"{icon}  {text}")
        w.setFont(_F(11))
        w.setStyleSheet(
            f"color:{C['text2']};background:{C['bg_panel']};"
            f"border:1px solid {C['border']};border-radius:8px;"
            f"padding:4px 12px;")
        return w

    # ── Table load ────────────────────────────────────────────

    def load(self, rows=None):
        if rows is None:
            rows = get_all_products(self.db_name)
        self.table.setRowCount(0)
        low = 0
        for rd in rows:
            code, name, cat, unit, _, price, stock, status, hsn, gst = rd
            r = self.table.rowCount()
            self.table.insertRow(r)

            for col, val in enumerate([code, name, cat, unit]):
                self.table.setItem(r, col, QTableWidgetItem(str(val or "")))

            gi = QTableWidgetItem(str(gst or ""))
            gi.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(r, 4, gi)

            pi = QTableWidgetItem(f"₹{float(price or 0):,.2f}")
            pi.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(r, 5, pi)

            prod    = get_product_full(self.db_name, code)
            reorder = prod.get("reorder_level", 0) if prod else 0
            si = QTableWidgetItem(str(stock or 0))
            si.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if stock is not None and reorder and int(stock) <= int(reorder):
                si.setForeground(QBrush(QColor(C["accent"])))
                si.setBackground(QBrush(QColor(C["danger_tint"])))
                low += 1
            self.table.setItem(r, 6, si)

            ri = QTableWidgetItem(str(reorder))
            ri.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(r, 7, ri)

            sti = QTableWidgetItem(str(status or ""))
            sti.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if status == "Active":
                sti.setForeground(QBrush(QColor(C["success"])))
                sti.setBackground(QBrush(QColor("#edfbf4")))
            elif status == "Draft":
                sti.setForeground(QBrush(QColor(C["warning"])))
                sti.setBackground(QBrush(QColor(C["warning_tint"])))
            else:
                sti.setForeground(QBrush(QColor(C["text3"])))
                sti.setBackground(QBrush(QColor(C["bg_panel"])))
            self.table.setItem(r, 8, sti)

            # Action buttons
            aw = QWidget(); al = QHBoxLayout(aw)
            al.setContentsMargins(4, 2, 4, 2); al.setSpacing(6)
            eb = QPushButton("✏️"); eb.setFixedSize(30, 30)
            eb.setCursor(Qt.CursorShape.PointingHandCursor)
            eb.setStyleSheet(
                f"QPushButton{{background:{C['accent_tint2']};color:{C['accent']};"
                f"border-radius:6px;border:none;font-size:14px;}}"
                f"QPushButton:hover{{background:{C['accent_border']};}}")
            eb.clicked.connect(lambda _, c=code: self._edit_requested(c))

            db = QPushButton("🗑️"); db.setFixedSize(30, 30)
            db.setCursor(Qt.CursorShape.PointingHandCursor)
            db.setStyleSheet(
                f"QPushButton{{background:{C['danger_tint']};color:{C['accent']};"
                f"border-radius:6px;border:none;font-size:14px;}}"
                f"QPushButton:hover{{background:#ffc5cc;}}")
            db.clicked.connect(lambda _, c=code: self._confirm_delete(c))
            al.addWidget(eb); al.addWidget(db)
            self.table.setCellWidget(r, 9, aw)
            self.table.setRowHeight(r, 44)

        total = self.table.rowCount()
        self._chip_total.setText(f"📦  {total} Products")
        self._chip_low.setText(f"⚠️  {low} Low Stock")
        col = C["accent"] if low else C["text3"]
        self._chip_low.setStyleSheet(
            f"color:{col};background:{C['bg_panel']};"
            f"border:1px solid {C['border']};border-radius:8px;padding:4px 12px;")

    def set_edit_callback(self, fn):  self._edit_cb = fn
    def set_add_callback(self, fn):
        self._add_btn.clicked.connect(fn)

    def _edit_requested(self, code):
        if hasattr(self, "_edit_cb"):
            self._edit_cb(code)

    def _on_search(self, text):
        text = text.strip()
        if not text:
            self.suggest_list.setVisible(False); self.load(); return
        suggestions = search_suggestions(self.db_name, text)
        self.suggest_list.clear()
        if suggestions:
            for code, name in suggestions:
                it = QListWidgetItem(f"  {code}  –  {name}")
                it.setData(Qt.ItemDataRole.UserRole, code)
                self.suggest_list.addItem(it)
            self.suggest_list.setVisible(True)
        else:
            self.suggest_list.setVisible(False)
        self.load(search_products(self.db_name, text))

    def _on_suggestion(self, item):
        code = item.data(Qt.ItemDataRole.UserRole)
        self.search_input.setText(code)
        self.suggest_list.setVisible(False)
        self.load(search_products(self.db_name, code))

    def _clear_search(self):
        self.search_input.clear()
        self.suggest_list.setVisible(False)
        self.load()

    def _confirm_delete(self, item_code):
        reply = QMessageBox.question(
            self, "Delete Product",
            f"Delete  '{item_code}'?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_product(self.db_name, item_code)
            self.load()


# ─────────────────────────────────────────────────────────────
#  PRODUCT PAGE  —  list + slide panel
# ─────────────────────────────────────────────────────────────
class ProductPage(QWidget):
    """
    Main product page.
    The table lives at full width; clicking '+ Add Product' or the ✏️ row
    button slides a panel in from the right — no page swap, no dialog.
    """

    def __init__(self, db_name, company_name="", on_back=None, parent=None):
        super().__init__(parent)
        self.db_name = db_name
        init_product_table(db_name)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        self.setStyleSheet(f"background:{C['bg_light']};")

        # ── List ─────────────────────────────────────────────
        self._list = ProductListWidget(db_name, parent=self)
        self._list.set_edit_callback(self._open_edit)
        self._list.set_add_callback(self._open_add)
        root.addWidget(self._list)
        self._list.load()

        # ── Slide panel ───────────────────────────────────────
        self._panel = _SlidePanel(self)
        self._form  = ProductFormWidget(db_name, parent=self._panel)
        fl = QVBoxLayout(self._panel)
        fl.setContentsMargins(0, 0, 0, 0); fl.setSpacing(0)
        fl.addWidget(self._form)

        self._form.cancel.connect(self._panel.slide_out)
        self._form.saved.connect(self._on_saved)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._panel.resize_to_parent()

    def _open_add(self):
        self._form.load_for_add()
        self._panel.slide_in()

    def _open_edit(self, item_code):
        self._form.load_for_edit(item_code)
        self._panel.slide_in()

    def _on_saved(self, _item_code):
        self._list.load()
        self._panel.slide_out()


# ─────────────────────────────────────────────────────────────
#  STANDALONE TEST
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    DB  = "billing_test.db"
    win = ProductPage(DB, company_name="Sri Murugan Traders")
    win.setWindowTitle("EvoAura — Products")
    win.resize(1200, 760)
    win.show()
    sys.exit(app.exec())