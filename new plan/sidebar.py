"""
sidebar.py  —  Evo Aura  •  Apple-Style Collapsible Sidebar
============================================================
PyQt6  |  Phosphor Icons (MIT)  |  macOS / Apple Music aesthetic

Usage:
    from sidebar import Sidebar
    sidebar = Sidebar(on_navigate=lambda key: print(key))
    # Toggle expand/collapse:
    sidebar.toggle()

Icon PNGs are loaded from ./icons/ folder (created by icon downloader).
"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QSizePolicy, QApplication, QGraphicsDropShadowEffect
)
from PyQt6.QtGui  import (
    QFont, QColor, QPixmap, QPainter, QIcon
)
from PyQt6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    QPoint, QSize, QRect, pyqtSignal
)

# ─────────────────────────────────────────────────────────────
#  DESIGN TOKENS  —  Apple Music / macOS Light
# ─────────────────────────────────────────────────────────────
C = dict(
    sidebar_bg      = "#F2F2F7",        # sidebar background
    sidebar_border  = "#D2D2D7",        # right edge border
    item_hover      = "#E5E5EA",        # hover tint
    item_active_bg  = "rgba(250,45,72,0.10)",
    item_active_bd  = "#FA2D48",        # left border
    text_primary    = "#1D1D1F",        # label text
    text_secondary  = "#6E6E73",        # section header text
    text_disabled   = "#A1A1A6",        # hint
    accent          = "#FA2D48",        # Apple Music pink/red
    flyout_bg       = "#FFFFFF",
    flyout_border   = "#D2D2D7",
    divider         = "#D2D2D7",
    brand_bg        = "rgba(250,45,72,0.08)",
    brand_border    = "rgba(250,45,72,0.22)",
)

FONT = "-apple-system, 'SF Pro Text', 'Segoe UI', Arial"

ICONS_DIR = os.path.join(os.path.dirname(__file__), "icons")

SIDEBAR_EXPANDED  = 260
SIDEBAR_COLLAPSED = 64


# ─────────────────────────────────────────────────────────────
#  NAV STRUCTURE
# ─────────────────────────────────────────────────────────────
NAV_ITEMS = [
    ("", [
        ("dashboard",     "Dashboard",        "home"),
    ]),
    ("Sales", [
        ("sale",          "New Sale",          "sale"),
        ("returns",       "Returns",           "returns"),
        ("bill_view",     "Bill View",         "bill_view"),
    ]),
    ("Inventory", [
        ("products",      "Products",          "products"),
        ("purchase_orders","Purchase Orders",  "purchase_orders"),
        ("suppliers",     "Suppliers",         "suppliers"),
        ("low_stock",     "Low Stock",         "low_stock"),
    ]),
    ("Customers", [
        ("customers",     "Customers",         "customers"),
        ("credit",        "Credit Mgmt",       "credit"),
        ("loyalty",       "Loyalty",           "loyalty"),
    ]),
    ("Finance", [
        ("pl_summary",    "P & L Summary",     "pl_summary"),
        ("expense",       "Expense Tracking",  "expenses"),
        ("gst",           "GST Breakdown",     "gst"),
        ("cashflow",      "Cash Flow",         "cashflow"),
    ]),
    ("Reports", [
        ("daybook",       "Day Book",          "day_book"),
        ("stock_report",  "Stock Report",      "stock_report"),
        ("trial_balance", "Trial Balance",     "trial_balance"),
        ("export",        "Export",            "export"),
    ]),
    ("Settings", [
        ("company",       "Company",           "company_settings"),
        ("users_roles",   "Users & Roles",     "users"),
        ("security",      "Security",          "security"),
        ("audit",         "Audit Log",         "audit_log"),
    ]),
]

# Section → icon key mapping (for collapsed header)
_SECTION_ICON = {
    "Sales":     "sale",
    "Inventory": "products",
    "Customers": "customers",
    "Finance":   "pl_summary",
    "Reports":   "stock_report",
    "Settings":  "security",
}


# ─────────────────────────────────────────────────────────────
#  ICON LOADER  — loads PNG and tints it programmatically
# ─────────────────────────────────────────────────────────────

def _load_icon(key: str, size: int = 18, color: str = "#1D1D1F") -> QIcon:
    """Load PNG from icons/ and tint to `color`."""
    path = os.path.join(ICONS_DIR, f"{key}.png")
    if not os.path.exists(path):
        return QIcon()

    pix = QPixmap(path).scaled(
        size, size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation
    )

    # Tint: paint a solid colour with SourceIn composition
    tinted = QPixmap(pix.size())
    tinted.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tinted)
    painter.drawPixmap(0, 0, pix)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(tinted.rect(), QColor(color))
    painter.end()

    return QIcon(tinted)


def _pixmap(key: str, size: int = 18, color: str = "#1D1D1F") -> QPixmap:
    path = os.path.join(ICONS_DIR, f"{key}.png")
    if not os.path.exists(path):
        return QPixmap()
    pix = QPixmap(path).scaled(
        size, size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation
    )
    tinted = QPixmap(pix.size())
    tinted.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tinted)
    painter.drawPixmap(0, 0, pix)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(tinted.rect(), QColor(color))
    painter.end()
    return tinted


# ─────────────────────────────────────────────────────────────
#  NAV BUTTON  — icon-only or icon + label
# ─────────────────────────────────────────────────────────────

class _NavButton(QWidget):
    clicked = pyqtSignal()

    def __init__(self, icon_key: str, label: str, active: bool = False):
        super().__init__()
        self._icon_key = icon_key
        self._label    = label
        self._active   = active
        self._hovered  = False
        self._expanded = True

        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMouseTracking(True)

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(10, 0, 10, 0)
        self._layout.setSpacing(10)

        self._icon_lbl = QLabel()
        self._icon_lbl.setFixedSize(20, 20)
        self._icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_lbl.setStyleSheet("background:transparent;border:none;")

        self._text_lbl = QLabel(label)
        self._text_lbl.setFont(QFont("SF Pro Text", 13))
        self._text_lbl.setStyleSheet(f"background:transparent;border:none;color:{C['text_primary']};")
        self._text_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        self._layout.addWidget(self._icon_lbl)
        self._layout.addWidget(self._text_lbl)
        self._layout.addStretch()

        self._refresh()

    def set_active(self, active: bool):
        self._active = active
        self._refresh()

    def set_expanded(self, expanded: bool):
        self._expanded = expanded
        self._text_lbl.setVisible(expanded)
        if expanded:
            self._layout.setContentsMargins(10, 0, 10, 0)
            self.setFixedHeight(38)
            self.setToolTip("")
        else:
            self._layout.setContentsMargins(0, 0, 0, 0)
            self.setFixedHeight(44)
            self.setToolTip(self._label)
        self._refresh()

    def _refresh(self):
        col = C["accent"] if self._active else (C["text_primary"] if self._hovered else C["text_secondary"])
        px  = _pixmap(self._icon_key, 18, col)
        if not px.isNull():
            self._icon_lbl.setPixmap(px)
        weight = "600" if self._active else "400"
        self._text_lbl.setStyleSheet(
            f"background:transparent;border:none;color:{col};font-weight:{weight};"
        )
        self.update()

    def paintEvent(self, e):
        from PyQt6.QtGui import QPainter, QBrush, QPen
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect().adjusted(2, 1, -2, -1)

        if self._active:
            painter.setBrush(QBrush(QColor(250, 45, 72, 25)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(r, 8, 8)
            # Left accent bar
            bar = QRect(2, 8, 3, self.height() - 16)
            painter.setBrush(QBrush(QColor(C["accent"])))
            painter.drawRoundedRect(bar, 2, 2)
        elif self._hovered:
            painter.setBrush(QBrush(QColor(C["item_hover"])))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(r, 8, 8)

    def enterEvent(self, e):
        self._hovered = True
        self._refresh()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self._refresh()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(e)


# ─────────────────────────────────────────────────────────────
#  FLYOUT ROW  — single item inside the flyout popup
# ─────────────────────────────────────────────────────────────

class _FlyoutRow(QWidget):
    def __init__(self, icon_key, label, key, is_active, on_nav, flyout):
        super().__init__()
        self._on_nav = on_nav
        self._flyout = flyout
        self._key    = key

        self.setFixedHeight(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("background:transparent;border:none;border-radius:8px;")

        rl = QHBoxLayout(self)
        rl.setContentsMargins(8, 0, 8, 0)
        rl.setSpacing(10)

        col = C["accent"] if is_active else C["text_primary"]

        il = QLabel()
        il.setFixedSize(18, 18)
        il.setAlignment(Qt.AlignmentFlag.AlignCenter)
        px = _pixmap(icon_key, 16, col)
        if not px.isNull():
            il.setPixmap(px)
        il.setStyleSheet("background:transparent;border:none;")

        tl = QLabel(label)
        tl.setFont(QFont("SF Pro Text", 13))
        tl.setStyleSheet(
            f"color:{col};background:transparent;border:none;"
            f"font-weight:{'600' if is_active else '400'};"
        )

        rl.addWidget(il)
        rl.addWidget(tl)
        rl.addStretch()

    def enterEvent(self, e):
        self.setStyleSheet(
            f"background:{C['item_hover']};border:none;border-radius:8px;"
        )
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.setStyleSheet("background:transparent;border:none;border-radius:8px;")
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._on_nav(self._key)
            self._flyout.hide()
        super().mousePressEvent(e)


# ─────────────────────────────────────────────────────────────
#  FLYOUT POPUP  (collapsed sidebar)
# ─────────────────────────────────────────────────────────────

class _FlyoutMenu(QFrame):

    def __init__(self, parent_window, title, items, on_nav, active_key):
        super().__init__(
            parent_window,
            Qt.WindowType.Tool |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(150)
        self._hide_timer.timeout.connect(self.hide)

        self.setFixedWidth(210)
        self.setStyleSheet(f"""
            QFrame {{
                background    : {C['flyout_bg']};
                border        : 1px solid {C['flyout_border']};
                border-radius : 12px;
            }}
        """)

        # Drop shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 40))
        self.setGraphicsEffect(shadow)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 10, 8, 10)
        lay.setSpacing(2)

        if title:
            hdr = QLabel(title.upper())
            hdr.setFont(QFont("SF Pro Text", 9, QFont.Weight.Bold))
            hdr.setStyleSheet(
                f"color:{C['text_disabled']};background:transparent;border:none;"
                f"padding:2px 6px 6px 6px;letter-spacing:1.1px;"
            )
            lay.addWidget(hdr)
            sep = QFrame()
            sep.setFixedHeight(1)
            sep.setStyleSheet(f"background:{C['divider']};border:none;margin:0 4px 4px 4px;")
            lay.addWidget(sep)

        for icon_key, label, key in items:
            is_active = (key == active_key)
            row = _FlyoutRow(icon_key, label, key, is_active, on_nav, self)
            lay.addWidget(row)

    def show_beside(self, trigger_widget: QWidget):
        self._hide_timer.stop()
        gp = trigger_widget.mapToGlobal(QPoint(0, 0))
        self.move(gp.x() + trigger_widget.width() + 6, gp.y() - 10)
        self.adjustSize()
        self.raise_()
        self.show()

    def keep_open(self):     self._hide_timer.stop()
    def schedule_hide(self): self._hide_timer.start()

    def enterEvent(self, e):
        self._hide_timer.stop()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hide_timer.start()
        super().leaveEvent(e)


# ─────────────────────────────────────────────────────────────
#  NAV GROUP WIDGET
# ─────────────────────────────────────────────────────────────

class _NavGroup(QWidget):

    def __init__(self, title, items, buttons_dict, on_nav,
                 active_key, start_expanded=True):
        super().__init__()
        self.setStyleSheet("background:transparent;")
        self._title           = title
        self._items           = items
        self._on_nav          = on_nav
        self._buttons_dict    = buttons_dict
        self._active_key      = active_key
        self._group_expanded  = start_expanded
        self._sidebar_expanded = True
        self._flyout          = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 2, 0, 2)
        root.setSpacing(0)

        # ── Section header ────────────────────────────────────
        if title:
            self._hdr = QWidget()
            self._hdr.setFixedHeight(32)
            self._hdr.setCursor(Qt.CursorShape.PointingHandCursor)
            self._hdr.setStyleSheet("background:transparent;border:none;")
            self._hdr.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

            self._hdr_layout = QHBoxLayout(self._hdr)
            self._hdr_layout.setContentsMargins(12, 0, 10, 0)
            self._hdr_layout.setSpacing(8)

            self._hdr_icon = QLabel()
            self._hdr_icon.setFixedSize(16, 16)
            self._hdr_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._hdr_icon.setStyleSheet("background:transparent;border:none;")

            self._hdr_text = QLabel(title.upper())
            self._hdr_text.setFont(QFont("SF Pro Text", 10, QFont.Weight.Medium))
            self._hdr_text.setStyleSheet(
                f"color:{C['text_secondary']};background:transparent;border:none;"
                f"letter-spacing:0.8px;"
            )
            self._hdr_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

            self._chevron = QLabel("▾")
            self._chevron.setFont(QFont("SF Pro Text", 10))
            self._chevron.setStyleSheet(f"color:{C['text_disabled']};background:transparent;border:none;")

            self._hdr_layout.addWidget(self._hdr_icon)
            self._hdr_layout.addWidget(self._hdr_text)
            self._hdr_layout.addStretch()
            self._hdr_layout.addWidget(self._chevron)

            self._hdr.mousePressEvent = lambda e: self._toggle_group()
            self._hdr.enterEvent      = lambda e: self._on_hdr_enter(e)
            self._hdr.leaveEvent      = lambda e: self._on_hdr_leave(e)

            root.addWidget(self._hdr)
        else:
            self._hdr = None

        # ── Items container ───────────────────────────────────
        self._items_w = QWidget()
        self._items_w.setStyleSheet("background:transparent;")
        items_lay = QVBoxLayout(self._items_w)
        items_lay.setContentsMargins(0, 0, 0, 4)
        items_lay.setSpacing(1)

        for icon_key, label, key in items:
            btn = _NavButton(icon_key, label, active=(key == active_key))
            btn.clicked.connect(lambda k=key: on_nav(k))
            items_lay.addWidget(btn)
            buttons_dict[key] = btn

        root.addWidget(self._items_w)

        if title:
            div = QFrame()
            div.setFixedHeight(1)
            div.setStyleSheet(
                f"background:{C['divider']};border:none;"
                f"margin:4px 12px;"
            )
            root.addWidget(div)

        self._items_w.setVisible(start_expanded)
        self._update_header(start_expanded)

    # ── Hover handlers ────────────────────────────────────────

    def _on_hdr_enter(self, e):
        self._hdr.setStyleSheet(
            f"background:{C['item_hover']};border:none;border-radius:8px;"
        )
        if not self._sidebar_expanded and self._title:
            self._get_flyout().show_beside(self._hdr)

    def _on_hdr_leave(self, e):
        self._hdr.setStyleSheet("background:transparent;border:none;")
        if not self._sidebar_expanded and self._flyout:
            self._flyout.schedule_hide()

    # ── Toggle ────────────────────────────────────────────────

    def _toggle_group(self):
        if not self._sidebar_expanded:
            return
        self._group_expanded = not self._group_expanded
        self._items_w.setVisible(self._group_expanded)
        self._update_header(self._group_expanded)

    def _update_header(self, expanded: bool):
        if not self._hdr:
            return
        icon_key = _SECTION_ICON.get(self._title, "")
        if self._sidebar_expanded:
            # Full header: icon + text + chevron
            self._hdr.setFixedHeight(32)
            px = _pixmap(icon_key, 14, C["text_secondary"])
            if not px.isNull():
                self._hdr_icon.setPixmap(px)
            self._hdr_icon.setVisible(True)
            self._hdr_text.setVisible(True)
            self._chevron.setVisible(True)
            self._chevron.setText("▾" if expanded else "▸")
            self._hdr_layout.setContentsMargins(12, 0, 10, 0)
        else:
            # Collapsed: large icon only, centered
            self._hdr.setFixedHeight(48)
            px = _pixmap(icon_key, 20, C["text_secondary"])
            if not px.isNull():
                self._hdr_icon.setPixmap(px)
            self._hdr_icon.setVisible(True)
            self._hdr_text.setVisible(False)
            self._chevron.setVisible(False)
            self._hdr_layout.setContentsMargins(0, 0, 0, 0)

    def set_sidebar_expanded(self, expanded: bool):
        self._sidebar_expanded = expanded
        self._update_header(self._group_expanded)
        if not expanded:
            self._items_w.setVisible(False)
        else:
            self._items_w.setVisible(self._group_expanded)
        if self._flyout:
            self._flyout.hide()

    # ── Flyout ────────────────────────────────────────────────

    def _get_flyout(self):
        if self._flyout is None:
            # Walk up to find the top-level window
            win = self.window()
            self._flyout = _FlyoutMenu(
                parent_window = win,
                title         = self._title,
                items         = self._items,
                on_nav        = self._on_nav,
                active_key    = self._active_key,
            )
        return self._flyout


# ─────────────────────────────────────────────────────────────
#  DIVIDER HELPER
# ─────────────────────────────────────────────────────────────

def _divider():
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet(f"background:{C['divider']};border:none;max-height:1px;")
    return f


# ─────────────────────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────────────────────

class Sidebar(QFrame):

    EXPANDED_W  = SIDEBAR_EXPANDED
    COLLAPSED_W = SIDEBAR_COLLAPSED

    def __init__(self, on_navigate):
        super().__init__()
        self.on_navigate  = on_navigate
        self._buttons     = {}          # key -> _NavButton
        self._groups      = []          # list[_NavGroup]
        self._active_key  = "home"
        self._is_expanded = True

        self.setMinimumWidth(self.EXPANDED_W)
        self.setMaximumWidth(self.EXPANDED_W)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(f"""
            QFrame {{
                background   : {C['sidebar_bg']};
                border       : none;
                border-right : 1px solid {C['sidebar_border']};
            }}
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 14, 8, 14)
        outer.setSpacing(0)

        # ── Brand / Logo row ──────────────────────────────────
        self._brand_row = QWidget()
        self._brand_row.setStyleSheet("background:transparent;")
        br_lay = QHBoxLayout(self._brand_row)
        br_lay.setContentsMargins(4, 0, 4, 0)
        br_lay.setSpacing(10)

        # Logo badge
        self._logo_badge = QWidget()
        self._logo_badge.setFixedSize(34, 34)
        self._logo_badge.setStyleSheet(
            f"background:{C['brand_bg']};border:1px solid {C['brand_border']};"
            f"border-radius:9px;"
        )
        lb_lay = QHBoxLayout(self._logo_badge)
        lb_lay.setContentsMargins(0, 0, 0, 0)
        logo_lbl = QLabel()
        logo_lbl.setFixedSize(20, 20)
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        px = _pixmap("logo", 18, C["accent"])
        if not px.isNull():
            logo_lbl.setPixmap(px)
        logo_lbl.setStyleSheet("background:transparent;border:none;")
        lb_lay.addWidget(logo_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        self._brand_name = QLabel("Evo Aura")
        self._brand_name.setFont(QFont("SF Pro Text", 15, QFont.Weight.Bold))
        self._brand_name.setStyleSheet(f"color:{C['text_primary']};background:transparent;border:none;")

        br_lay.addWidget(self._logo_badge)
        br_lay.addWidget(self._brand_name)
        br_lay.addStretch()

        outer.addWidget(self._brand_row)
        outer.addSpacing(14)
        outer.addWidget(_divider())
        outer.addSpacing(8)

        # ── Scrollable nav ────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea  {{ background:transparent; border:none; }}
            QScrollBar:vertical {{
                background : {C['sidebar_bg']}; width:4px; border-radius:2px;
            }}
            QScrollBar::handle:vertical {{
                background : {C['sidebar_border']}; border-radius:2px; min-height:20px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
        """)

        nav_w = QWidget()
        nav_w.setStyleSheet("background:transparent;")
        nav_lay = QVBoxLayout(nav_w)
        nav_lay.setContentsMargins(0, 0, 0, 0)
        nav_lay.setSpacing(0)
        nav_lay.setAlignment(Qt.AlignmentFlag.AlignTop)

        for i, (section_title, items) in enumerate(NAV_ITEMS):
            grp = _NavGroup(
                title          = section_title,
                items          = items,
                buttons_dict   = self._buttons,
                on_nav         = self._nav,
                active_key     = "home",
                start_expanded = (i == 0),      # only Dashboard expanded
            )
            nav_lay.addWidget(grp)
            self._groups.append(grp)

        scroll.setWidget(nav_w)
        outer.addWidget(scroll, 1)

        # ── Bottom user row ───────────────────────────────────
        outer.addSpacing(8)
        outer.addWidget(_divider())
        outer.addSpacing(10)

        self._bottom_row = QWidget()
        self._bottom_row.setStyleSheet("background:transparent;")
        bot_lay = QHBoxLayout(self._bottom_row)
        bot_lay.setContentsMargins(4, 0, 4, 0)
        bot_lay.setSpacing(10)

        avatar = QWidget()
        avatar.setFixedSize(30, 30)
        avatar.setStyleSheet(
            f"background:{C['brand_bg']};border:1px solid {C['brand_border']};"
            f"border-radius:15px;"
        )
        av_lay = QHBoxLayout(avatar)
        av_lay.setContentsMargins(0, 0, 0, 0)
        av_lbl = QLabel("EA")
        av_lbl.setFont(QFont("SF Pro Text", 9, QFont.Weight.Bold))
        av_lbl.setStyleSheet(f"color:{C['accent']};background:transparent;border:none;")
        av_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av_lay.addWidget(av_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        self._ver_lbl = QLabel("Evo Aura  v1.0")
        self._ver_lbl.setFont(QFont("SF Pro Text", 10))
        self._ver_lbl.setStyleSheet(f"color:{C['text_disabled']};background:transparent;border:none;")

        bot_lay.addWidget(avatar)
        bot_lay.addWidget(self._ver_lbl)
        bot_lay.addStretch()
        outer.addWidget(self._bottom_row)

        QTimer.singleShot(0, lambda: self._apply_mode(True))

    # ── Toggle Expand / Collapse ──────────────────────────────

    def toggle(self):
        self._is_expanded = not self._is_expanded
        target = self.EXPANDED_W if self._is_expanded else self.COLLAPSED_W

        for prop in (b"minimumWidth", b"maximumWidth"):
            anim = QPropertyAnimation(self, prop, self)
            anim.setDuration(220)
            anim.setStartValue(self.width())
            anim.setEndValue(target)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

        QTimer.singleShot(30, lambda: self._apply_mode(self._is_expanded))

    def _apply_mode(self, expanded: bool):
        self._brand_name.setVisible(expanded)
        self._ver_lbl.setVisible(expanded)
        for btn in self._buttons.values():
            btn.set_expanded(expanded)
        for grp in self._groups:
            grp.set_sidebar_expanded(expanded)
        # Center the logo badge when collapsed
        br_lay = self._brand_row.layout()
        if not expanded:
            br_lay.setContentsMargins(0, 0, 0, 0)
            self._logo_badge.setStyleSheet(
                f"background:{C['brand_bg']};border:1px solid {C['brand_border']};"
                f"border-radius:9px;margin:0 auto;"
            )
        else:
            br_lay.setContentsMargins(4, 0, 4, 0)

    # ── Navigation ────────────────────────────────────────────

    def _nav(self, key: str):
        if self._active_key in self._buttons:
            self._buttons[self._active_key].set_active(False)
        self._active_key = key
        if key in self._buttons:
            self._buttons[key].set_active(True)
        self.on_navigate(key)

    def set_active(self, key: str):
        """Update highlight without firing navigation callback."""
        if self._active_key in self._buttons:
            self._buttons[self._active_key].set_active(False)
        self._active_key = key
        if key in self._buttons:
            self._buttons[key].set_active(True)


# ─────────────────────────────────────────────────────────────
#  STANDALONE TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    win = QWidget()
    win.setWindowTitle("Sidebar Preview — Evo Aura")
    win.resize(900, 660)
    win.setStyleSheet("background:#F5F5F7;")

    layout = QHBoxLayout(win)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)

    def on_nav(key):
        print(f"Navigate → {key}")
        content.setText(f"📄  {key.replace('_',' ').title()}")

    sidebar = Sidebar(on_navigate=on_nav)
    layout.addWidget(sidebar)

    # Toggle button in topbar
    topbar = QWidget()
    topbar.setFixedHeight(52)
    topbar.setStyleSheet("background:#FFFFFF;border-bottom:1px solid #D2D2D7;")
    tbl = QHBoxLayout(topbar)
    tbl.setContentsMargins(16, 0, 16, 0)

    toggle_btn = QPushButton()
    toggle_btn.setFixedSize(32, 32)
    toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    px = _pixmap("menus" if os.path.exists(os.path.join(ICONS_DIR, "menus.png")) else "audit", 18, "#1D1D1F")
    # Use a hamburger-style label
    toggle_btn.setText("☰")
    toggle_btn.setStyleSheet("""
        QPushButton {
            background   : transparent;
            border       : 1px solid #D2D2D7;
            border-radius: 8px;
            font-size    : 16px;
            color        : #1D1D1F;
        }
        QPushButton:hover { background: #E5E5EA; }
        QPushButton:pressed { background: #D2D2D7; }
    """)
    toggle_btn.clicked.connect(sidebar.toggle)
    tbl.addWidget(toggle_btn)

    title_lbl = QLabel("Evo Aura")
    title_lbl.setFont(QFont("SF Pro Text", 14, QFont.Weight.Bold))
    title_lbl.setStyleSheet("color:#1D1D1F;background:transparent;")
    tbl.addWidget(title_lbl)
    tbl.addStretch()

    right = QWidget()
    right.setStyleSheet("background:#F5F5F7;")
    rl = QVBoxLayout(right)
    rl.setContentsMargins(0, 0, 0, 0)
    rl.setSpacing(0)
    rl.addWidget(topbar)

    content = QLabel("🏠  Dashboard")
    content.setAlignment(Qt.AlignmentFlag.AlignCenter)
    content.setFont(QFont("SF Pro Text", 22, QFont.Weight.Bold))
    content.setStyleSheet("color:#1D1D1F;background:transparent;")
    rl.addWidget(content, 1)

    layout.addWidget(right, 1)

    win.showMaximized()
    sys.exit(app.exec())