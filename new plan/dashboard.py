"""
dashboard.py  —  Evo Aura  •  Professional Dashboard
=====================================================
Drop-in replacement for the Dashboard class in new_claude.py.

Usage in new_claude.py:
    from dashboard import Dashboard          # replace the inline class
"""

import sqlite3
from datetime import datetime, date, timedelta

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QStackedWidget,
    QGridLayout, QSizePolicy, QInputDialog, QLineEdit,
    QMessageBox, QApplication, QSpacerItem
)
from PyQt5.QtGui  import QFont, QPixmap, QColor, QPainter, QLinearGradient, QBrush
from PyQt5.QtCore import Qt, QTimer, QSize, QPropertyAnimation, QEasingCurve, QPoint
from sidebar import Sidebar


# ─────────────────────────────────────────────────────────────
#  DESIGN TOKENS
# ─────────────────────────────────────────────────────────────

C_PRIMARY    = "#1a7fe8"
C_PRIMARY_D  = "#1565c0"
C_PRIMARY_L  = "#eef5ff"
C_ACCENT     = "#00c896"          # green — positive KPIs
C_WARN       = "#f59e0b"          # amber
C_DANGER     = "#ef4444"          # red
C_SIDEBAR    = "#0f172a"          # dark navy
C_SIDEBAR_H  = "#1e293b"          # hover
C_SIDEBAR_A  = "#1a7fe8"          # active pill
C_BG         = "#f1f5f9"
C_CARD       = "#ffffff"
C_BORDER     = "#e2e8f0"
C_TEXT       = "#1e293b"
C_TEXT_MUTED = "#64748b"

FONT_BODY  = "Segoe UI"
FONT_MONO  = "Consolas"

# ─────────────────────────────────────────────────────────────
#  LIVE STATS  (safe — returns 0 if tables missing)
# ─────────────────────────────────────────────────────────────

def _q(db, sql, params=()):
    try:
        with sqlite3.connect(db) as c:
            return c.execute(sql, params).fetchone()
    except Exception:
        return None


def load_dashboard_stats(db: str) -> dict:
    today       = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()
    yesterday   = (date.today() - timedelta(days=1)).isoformat()

    def safe(row, idx=0, default=0):
        if row and row[idx] is not None:
            return row[idx]
        return default

    # ── today's revenue ──────────────────────────────────────
    today_rev = safe(_q(db,
        "SELECT SUM(grand_total) FROM invoices WHERE date(date)=?", (today,)))
    yest_rev  = safe(_q(db,
        "SELECT SUM(grand_total) FROM invoices WHERE date(date)=?", (yesterday,)))

    # ── month revenue ────────────────────────────────────────
    month_rev = safe(_q(db,
        "SELECT SUM(grand_total) FROM invoices WHERE date(date)>=?", (month_start,)))

    # ── invoice counts ───────────────────────────────────────
    today_inv = safe(_q(db,
        "SELECT COUNT(*) FROM invoices WHERE date(date)=?", (today,)))
    total_inv = safe(_q(db, "SELECT COUNT(*) FROM invoices"))

    # ── products ─────────────────────────────────────────────
    total_products  = safe(_q(db,
        "SELECT COUNT(*) FROM products WHERE status='Active'"))
    low_stock_count = safe(_q(db,
        """SELECT COUNT(*) FROM products
           WHERE status='Active' AND stock<=reorder_level AND reorder_level>0"""))
    out_of_stock    = safe(_q(db,
        "SELECT COUNT(*) FROM products WHERE status='Active' AND stock=0"))

    # ── recent invoices ───────────────────────────────────────
    try:
        with sqlite3.connect(db) as c:
            recent = c.execute(
                """SELECT invoice_id, date, grand_total
                   FROM invoices ORDER BY date DESC LIMIT 6"""
            ).fetchall()
    except Exception:
        recent = []

    # ── top 5 products today ─────────────────────────────────
    try:
        with sqlite3.connect(db) as c:
            top_products = c.execute(
                """SELECT ii.product_name, SUM(ii.quantity) as qty,
                          SUM(ii.total) as rev
                   FROM invoice_items ii
                   JOIN invoices inv ON ii.invoice_id=inv.invoice_id
                   WHERE date(inv.date)=?
                   GROUP BY ii.product_name
                   ORDER BY rev DESC LIMIT 5""",
                (today,)
            ).fetchall()
    except Exception:
        top_products = []

    # ── revenue trend  (last 7 days) ─────────────────────────
    trend = []
    for i in range(6, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        r = safe(_q(db,
            "SELECT SUM(grand_total) FROM invoices WHERE date(date)=?", (d,)))
        trend.append((d, float(r)))

    rev_delta_pct = 0.0
    if yest_rev > 0:
        rev_delta_pct = ((today_rev - yest_rev) / yest_rev) * 100

    return {
        "today_rev":       float(today_rev),
        "month_rev":       float(month_rev),
        "today_inv":       int(today_inv),
        "total_inv":       int(total_inv),
        "total_products":  int(total_products),
        "low_stock":       int(low_stock_count),
        "out_of_stock":    int(out_of_stock),
        "rev_delta_pct":   rev_delta_pct,
        "recent_invoices": recent,
        "top_products":    top_products,
        "trend":           trend,
    }


# ─────────────────────────────────────────────────────────────
#  REUSABLE COMPONENTS
# ─────────────────────────────────────────────────────────────

def _lbl(text, size=13, bold=False, color=C_TEXT, align=Qt.AlignLeft):
    l = QLabel(text)
    w = QFont.Bold if bold else QFont.Normal
    l.setFont(QFont(FONT_BODY, size, w))
    l.setStyleSheet(f"color:{color}; background:transparent;")
    l.setAlignment(align)
    return l


def _divider():
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setStyleSheet(f"background:{C_BORDER}; border:none; max-height:1px;")
    return f


class KpiCard(QFrame):
    """Single KPI tile — icon  |  label / value  |  delta badge."""

    def __init__(self, icon, title, value, delta=None,
                 delta_positive=True, accent=C_PRIMARY):
        super().__init__()
        self.setObjectName("kpi")
        self.setFixedHeight(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet(f"""
            QFrame#kpi {{
                background    : {C_CARD};
                border        : 1px solid {C_BORDER};
                border-radius : 14px;
            }}
        """)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(14)

        # icon bubble
        icon_lbl = QLabel(icon)
        icon_lbl.setFixedSize(48, 48)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet(f"""
            background    : {accent}22;
            border-radius : 12px;
            font-size     : 22px;
            color         : {accent};
        """)
        lay.addWidget(icon_lbl)

        # text stack
        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        title_lbl = QLabel(title)
        title_lbl.setFont(QFont(FONT_BODY, 11))
        title_lbl.setStyleSheet(f"color:{C_TEXT_MUTED}; background:transparent;")

        val_lbl = QLabel(str(value))
        val_lbl.setFont(QFont(FONT_BODY, 22, QFont.Bold))
        val_lbl.setStyleSheet(f"color:{C_TEXT}; background:transparent;")

        text_col.addWidget(title_lbl)
        text_col.addWidget(val_lbl)
        lay.addLayout(text_col)
        lay.addStretch()

        # delta badge
        if delta is not None:
            sign  = "▲" if delta_positive else "▼"
            color = C_ACCENT if delta_positive else C_DANGER
            d_lbl = QLabel(f"{sign} {delta}")
            d_lbl.setFont(QFont(FONT_BODY, 10, QFont.Bold))
            d_lbl.setStyleSheet(f"""
                background:{color}22; color:{color};
                border-radius:8px; padding:3px 8px;
            """)
            d_col = QVBoxLayout()
            d_col.addWidget(d_lbl, alignment=Qt.AlignTop | Qt.AlignRight)
            d_col.addStretch()
            lay.addLayout(d_col)


class SparkBar(QWidget):
    """Tiny 7-day revenue sparkbar painted with QPainter."""

    def __init__(self, trend: list):
        super().__init__()
        self.trend = trend
        self.setFixedHeight(44)
        self.setMinimumWidth(140)

    def paintEvent(self, _):
        if not self.trend:
            return
        vals = [v for _, v in self.trend]
        mx   = max(vals) if max(vals) > 0 else 1
        p    = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w    = self.width()
        h    = self.height()
        n    = len(vals)
        bw   = max(4, (w - (n - 1) * 3) // n)

        for i, v in enumerate(vals):
            bh  = max(4, int((v / mx) * (h - 6)))
            x   = i * (bw + 3)
            y   = h - bh
            col = QColor(C_PRIMARY) if i < n - 1 else QColor(C_ACCENT)
            p.setBrush(QBrush(col))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(x, y, bw, bh, 3, 3)
        p.end()


# ─────────────────────────────────────────────────────────────
#  HOME PAGE  (the scrollable inner content)
# ─────────────────────────────────────────────────────────────

class HomePage(QWidget):

    def __init__(self, db_name, company_name, logo_pixmap, username,
                 open_billing_cb, open_products_cb):
        super().__init__()
        self.db_name          = db_name
        self.open_billing_cb  = open_billing_cb
        self.open_products_cb = open_products_cb
        self.setStyleSheet(f"background:{C_BG};")

        # outer scroll
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background:transparent; border:none;")

        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        self._root = QVBoxLayout(inner)
        self._root.setContentsMargins(28, 24, 28, 28)
        self._root.setSpacing(22)

        # ── Welcome banner ────────────────────────────────────
        self._root.addWidget(self._build_banner(company_name, logo_pixmap, username))

        # ── KPI row (populated on refresh) ───────────────────
        self._kpi_row = QHBoxLayout()
        self._kpi_row.setSpacing(14)
        self._root.addLayout(self._kpi_row)

        # ── Middle row: sparkline  +  quick actions ───────────
        mid = QHBoxLayout()
        mid.setSpacing(14)
        self._trend_card = self._build_trend_card()
        mid.addWidget(self._trend_card, 3)
        mid.addWidget(self._build_quick_actions(), 2)
        self._root.addLayout(mid)

        # ── Bottom row: recent invoices  +  top products ──────
        bot = QHBoxLayout()
        bot.setSpacing(14)
        self._recent_card = self._build_recent_card()
        bot.addWidget(self._recent_card, 3)
        self._top_card = self._build_top_products_card()
        bot.addWidget(self._top_card, 2)
        self._root.addLayout(bot)

        self._root.addStretch()
        scroll.setWidget(inner)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self.refresh()

        # auto-refresh every 60 s
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(60_000)

    # ── Banner ────────────────────────────────────────────────

    def _build_banner(self, company_name, logo_pixmap, username):
        banner = QFrame()
        banner.setFixedHeight(100)
        banner.setStyleSheet(f"""
            QFrame {{
                background   : qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {C_PRIMARY}, stop:1 #0ea5e9
                );
                border-radius: 16px;
            }}
        """)
        lay = QHBoxLayout(banner)
        lay.setContentsMargins(24, 0, 24, 0)
        lay.setSpacing(16)

        if logo_pixmap and not logo_pixmap.isNull():
            lbl = QLabel()
            lbl.setFixedSize(64, 64)
            lbl.setPixmap(logo_pixmap.scaled(
                64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            lbl.setStyleSheet(
                "background:white; border-radius:10px; padding:3px;")
            lay.addWidget(lbl)

        col = QVBoxLayout()
        col.setSpacing(2)
        hour  = datetime.now().hour
        greet = ("Good morning" if hour < 12
                 else "Good afternoon" if hour < 17
                 else "Good evening")
        col.addWidget(_lbl(f"{greet}, {username} 👋", 11, color="#bfdbfe"))
        col.addWidget(_lbl(company_name, 20, bold=True, color="#ffffff"))
        col.addWidget(_lbl(datetime.now().strftime("%d %b %Y  •  %H:%M"),
                           10, color="#93c5fd"))
        lay.addLayout(col)
        lay.addStretch()

        # live clock
        self._clock = QLabel()
        self._clock.setFont(QFont(FONT_MONO, 24, QFont.Bold))
        self._clock.setStyleSheet("color:white; background:transparent;")
        lay.addWidget(self._clock)

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._tick_clock)
        self._clock_timer.start(1000)
        self._tick_clock()

        return banner

    def _tick_clock(self):
        self._clock.setText(datetime.now().strftime("%H:%M:%S"))

    # ── Trend card ────────────────────────────────────────────

    def _build_trend_card(self):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{ background:{C_CARD}; border:1px solid {C_BORDER};
                      border-radius:14px; }}
        """)
        self._trend_layout = QVBoxLayout(card)
        self._trend_layout.setContentsMargins(20, 16, 20, 16)
        self._trend_layout.setSpacing(8)
        return card

    def _rebuild_trend(self, stats):
        lay = self._trend_layout
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                nested = item.layout()
                while nested.count():
                    n = nested.takeAt(0)
                    if n.widget():
                        n.widget().setParent(None)

        hdr = QHBoxLayout()
        hdr.addWidget(_lbl("7-Day Revenue Trend", 13, bold=True))
        hdr.addStretch()
        total_7 = sum(v for _, v in stats["trend"])
        hdr.addWidget(_lbl(f"₹ {total_7:,.0f}", 13, bold=True, color=C_PRIMARY))
        lay.addLayout(hdr)
        lay.addWidget(_divider())

        spark = SparkBar(stats["trend"])
        lay.addWidget(spark)

        # day labels
        day_row = QHBoxLayout()
        day_row.setSpacing(0)
        for d, v in stats["trend"]:
            try:
                day_name = datetime.strptime(d, "%Y-%m-%d").strftime("%a")
            except Exception:
                day_name = ""
            dl = QLabel(day_name)
            dl.setAlignment(Qt.AlignCenter)
            dl.setFont(QFont(FONT_BODY, 8))
            dl.setStyleSheet(f"color:{C_TEXT_MUTED}; background:transparent;")
            day_row.addWidget(dl)
        lay.addLayout(day_row)
        lay.addStretch()

    # ── Quick actions ─────────────────────────────────────────

    def _build_quick_actions(self):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{ background:{C_CARD}; border:1px solid {C_BORDER};
                      border-radius:14px; }}
        """)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(10)

        lay.addWidget(_lbl("Quick Actions", 13, bold=True))
        lay.addWidget(_divider())

        actions = [
            ("🧾  New Sale",        C_PRIMARY, self.open_billing_cb),
            ("📦  Add Product",     "#7c3aed",  self.open_products_cb),
            ("🔁  Process Return",  C_WARN,     lambda: None),
            ("📊  View Reports",    C_ACCENT,   lambda: None),
        ]
        for label, color, cb in actions:
            btn = QPushButton(label)
            btn.setFixedHeight(38)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background  : {color}18;
                    color       : {color};
                    border      : 1px solid {color}44;
                    border-radius: 8px;
                    font-size   : 13px;
                    font-weight : 600;
                    text-align  : left;
                    padding     : 0 14px;
                }}
                QPushButton:hover {{
                    background : {color}30;
                    border     : 1px solid {color}88;
                }}
            """)
            btn.clicked.connect(cb)
            lay.addWidget(btn)

        lay.addStretch()
        return card

    # ── Recent invoices ───────────────────────────────────────

    def _build_recent_card(self):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{ background:{C_CARD}; border:1px solid {C_BORDER};
                      border-radius:14px; }}
        """)
        self._recent_layout = QVBoxLayout(card)
        self._recent_layout.setContentsMargins(20, 16, 20, 16)
        self._recent_layout.setSpacing(6)
        return card

    def _rebuild_recent(self, stats):
        lay = self._recent_layout
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                nested = item.layout()
                while nested.count():
                    n = nested.takeAt(0)
                    if n.widget():
                        n.widget().setParent(None)

        hdr = QHBoxLayout()
        hdr.addWidget(_lbl("Recent Invoices", 13, bold=True))
        hdr.addStretch()
        hdr.addWidget(_lbl(f"Total: {stats['total_inv']}", 11, color=C_TEXT_MUTED))
        lay.addLayout(hdr)
        lay.addWidget(_divider())

        if not stats["recent_invoices"]:
            lay.addWidget(_lbl("No invoices yet.", 12,
                               color=C_TEXT_MUTED, align=Qt.AlignCenter))
        else:
            hr = QHBoxLayout()
            for txt, stretch in [("Invoice", 2), ("Date", 2), ("Amount", 1)]:
                hr.addWidget(_lbl(txt, 10, bold=True, color=C_TEXT_MUTED), stretch)
            lay.addLayout(hr)

            for inv_id, dt, total in stats["recent_invoices"]:
                row = QFrame()
                row.setFixedHeight(36)
                row.setStyleSheet(f"""
                    QFrame {{ background:transparent; border-radius:6px; }}
                    QFrame:hover {{ background:{C_PRIMARY_L}; }}
                """)
                rl = QHBoxLayout(row)
                rl.setContentsMargins(0, 0, 0, 0)
                rl.setSpacing(0)

                try:
                    dt_fmt = datetime.strptime(
                        dt, "%Y-%m-%d %H:%M:%S").strftime("%d %b %H:%M")
                except Exception:
                    dt_fmt = dt or ""

                id_l = _lbl(inv_id, 12, color=C_PRIMARY)
                dt_l = _lbl(dt_fmt, 11, color=C_TEXT_MUTED)
                am_l = _lbl(f"₹{float(total or 0):,.2f}", 12, bold=True)
                am_l.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

                rl.addWidget(id_l, 2)
                rl.addWidget(dt_l, 2)
                rl.addWidget(am_l, 1)
                lay.addWidget(row)

        lay.addStretch()

    # ── Top products ──────────────────────────────────────────

    def _build_top_products_card(self):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{ background:{C_CARD}; border:1px solid {C_BORDER};
                      border-radius:14px; }}
        """)
        self._top_layout = QVBoxLayout(card)
        self._top_layout.setContentsMargins(20, 16, 20, 16)
        self._top_layout.setSpacing(8)
        return card

    def _rebuild_top(self, stats):
        lay = self._top_layout
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                nested = item.layout()
                while nested.count():
                    n = nested.takeAt(0)
                    if n.widget():
                        n.widget().setParent(None)

        lay.addWidget(_lbl("Top Products Today", 13, bold=True))
        lay.addWidget(_divider())

        if not stats["top_products"]:
            lay.addWidget(_lbl("No sales today yet.", 12,
                               color=C_TEXT_MUTED, align=Qt.AlignCenter))
        else:
            max_rev = stats["top_products"][0][2] if stats["top_products"] else 1
            colors  = [C_PRIMARY, C_ACCENT, C_WARN, "#a855f7", "#ec4899"]
            for i, (name, qty, rev) in enumerate(stats["top_products"], 1):
                row_w = QWidget()
                row_w.setStyleSheet("background:transparent;")
                rl = QVBoxLayout(row_w)
                rl.setContentsMargins(0, 2, 0, 2)
                rl.setSpacing(3)

                top_r = QHBoxLayout()
                top_r.addWidget(_lbl(f"{i}. {name}", 12))
                top_r.addStretch()
                top_r.addWidget(
                    _lbl(f"₹{rev:,.0f}", 12, bold=True, color=C_PRIMARY))
                rl.addLayout(top_r)

                # mini progress bar
                bar_bg = QFrame()
                bar_bg.setFixedHeight(4)
                bar_bg.setStyleSheet(
                    "background:#e2e8f0; border-radius:2px;")
                rl.addWidget(bar_bg)

                pct      = min(int((rev / max(max_rev, 1)) * 100), 100)
                bar_fill = QFrame(bar_bg)
                bar_fill.setFixedHeight(4)
                bar_fill.setStyleSheet(
                    f"background:{colors[(i - 1) % len(colors)]};"
                    f" border-radius:2px;")
                bar_fill.setFixedWidth(max(4, pct * 2))

                lay.addWidget(row_w)

        lay.addStretch()

    # ── KPI row ───────────────────────────────────────────────

    def _rebuild_kpis(self, stats):
        lay = self._kpi_row
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                nested = item.layout()
                while nested.count():
                    n = nested.takeAt(0)
                    if n.widget():
                        n.widget().setParent(None)

        delta_str = f"{abs(stats['rev_delta_pct']):.1f}% vs yesterday"
        pos       = stats["rev_delta_pct"] >= 0

        kpis = [
            ("💰", "Today's Revenue",
             f"₹{stats['today_rev']:,.0f}",
             delta_str, pos, C_PRIMARY),
            ("📅", "Month Revenue",
             f"₹{stats['month_rev']:,.0f}",
             None, True, C_ACCENT),
            ("🧾", "Today's Invoices",
             str(stats["today_inv"]),
             f"{stats['total_inv']} total", True, "#7c3aed"),
            ("📦", "Active Products",
             str(stats["total_products"]),
             None, True, "#0ea5e9"),
            ("⚠️", "Low / Out of Stock",
             f"{stats['low_stock']} / {stats['out_of_stock']}",
             "needs attention" if stats["low_stock"] > 0 else "all good",
             stats["low_stock"] == 0, C_WARN),
        ]

        for icon, title, val, delta, dp, acc in kpis:
            card = KpiCard(icon, title, val, delta, dp, acc)
            lay.addWidget(card)

    # ── Public refresh ────────────────────────────────────────

    def refresh(self):
        stats = load_dashboard_stats(self.db_name)
        self._rebuild_kpis(stats)
        self._rebuild_trend(stats)
        self._rebuild_recent(stats)
        self._rebuild_top(stats)


# ─────────────────────────────────────────────────────────────
#  COMING SOON PAGE
# ─────────────────────────────────────────────────────────────

class ComingSoonPage(QWidget):
    def __init__(self, icon, title, subtitle=""):
        super().__init__()
        self.setStyleSheet(f"background:{C_BG};")
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(12)

        e = QLabel(icon)
        e.setFont(QFont(FONT_BODY, 52))
        e.setAlignment(Qt.AlignCenter)
        e.setStyleSheet("background:transparent;")
        lay.addWidget(e)

        lay.addWidget(_lbl(title, 22, bold=True, align=Qt.AlignCenter))
        if subtitle:
            lay.addWidget(_lbl(subtitle, 13, color=C_TEXT_MUTED,
                               align=Qt.AlignCenter))

        badge = QLabel("🚀  Coming Soon")
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"""
            background:{C_PRIMARY}18; color:{C_PRIMARY};
            border:1px solid {C_PRIMARY}44;
            border-radius:20px; padding:6px 20px;
            font-size:13px; font-weight:700;
        """)
        lay.addWidget(badge, alignment=Qt.AlignCenter)

# ─────────────────────────────────────────────────────────────
#  NAV BUTTON  (child item inside flyout or expanded sidebar)
# ─────────────────────────────────────────────────────────────

class TopBar(QFrame):

    def __init__(self, username, on_settings, on_user_security, on_logout,
                 on_toggle=None):
        super().__init__()
        self.setFixedHeight(60)
        self.setStyleSheet(f"""
            QFrame {{
                background    : {C_CARD};
                border-bottom : 1px solid {C_BORDER};
            }}
        """)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 20, 0)
        lay.setSpacing(10)

        # ── ☰ Toggle button ───────────────────────────────────
        toggle_btn = QPushButton("☰")
        toggle_btn.setFixedSize(38, 38)
        toggle_btn.setCursor(Qt.PointingHandCursor)
        toggle_btn.setStyleSheet(f"""
            QPushButton {{
                background    : {C_BG};
                border        : 1px solid {C_BORDER};
                border-radius : 10px;
                font-size     : 18px;
                color         : {C_TEXT};
            }}
            QPushButton:hover {{
                background   : {C_PRIMARY_L};
                color        : {C_PRIMARY};
                border-color : {C_PRIMARY};
            }}
            QPushButton:pressed {{ background: {C_PRIMARY}22; }}
        """)
        toggle_btn.setToolTip("Toggle sidebar  (Ctrl+\\)")
        if on_toggle:
            toggle_btn.clicked.connect(on_toggle)
        lay.addWidget(toggle_btn)
        lay.addSpacing(4)

        self.page_title = QLabel("Dashboard")
        self.page_title.setFont(QFont(FONT_BODY, 15, QFont.Bold))
        self.page_title.setStyleSheet(f"color:{C_TEXT}; background:transparent;")
        lay.addWidget(self.page_title)
        lay.addStretch()

        # search hint
        hint = QLabel("🔍  Quick search  (coming soon)")
        hint.setStyleSheet(f"""
            color          : {C_TEXT_MUTED};
            background     : {C_BG};
            border         : 1px solid {C_BORDER};
            border-radius  : 8px;
            padding        : 4px 14px;
            font-size      : 12px;
        """)
        hint.setFixedHeight(32)
        hint.setMinimumWidth(240)
        lay.addWidget(hint)
        lay.addSpacing(8)

        # user button
        user_btn = QPushButton(f"👤  {username}")
        user_btn.setCursor(Qt.PointingHandCursor)
        user_btn.setFixedHeight(32)
        user_btn.setStyleSheet(f"""
            QPushButton {{
                background : transparent;
                border     : none;
                font-size  : 13px;
                color      : {C_TEXT};
                padding    : 0 8px;
            }}
            QPushButton:hover {{
                background    : {C_PRIMARY_L};
                border-radius : 8px;
                color         : {C_PRIMARY};
            }}
        """)
        user_btn.clicked.connect(on_user_security)
        lay.addWidget(user_btn)

        # settings
        set_btn = QPushButton("⚙️")
        set_btn.setFixedSize(32, 32)
        set_btn.setCursor(Qt.PointingHandCursor)
        set_btn.setStyleSheet(f"""
            QPushButton {{
                background    : {C_BG};
                border        : 1px solid {C_BORDER};
                border-radius : 8px;
                font-size     : 15px;
                color         : {C_TEXT_MUTED};
            }}
            QPushButton:hover {{
                background : {C_PRIMARY_L};
                color      : {C_PRIMARY};
            }}
        """)
        set_btn.setToolTip("Company Settings")
        set_btn.clicked.connect(on_settings)
        lay.addWidget(set_btn)

        # logout
        lg_btn = QPushButton("Logout")
        lg_btn.setFixedSize(72, 32)
        lg_btn.setCursor(Qt.PointingHandCursor)
        lg_btn.setStyleSheet(f"""
            QPushButton {{
                background    : {C_DANGER};
                color         : white;
                border        : none;
                border-radius : 8px;
                font-size     : 12px;
                font-weight   : 700;
            }}
            QPushButton:hover {{ background: #dc2626; }}
        """)
        lg_btn.clicked.connect(on_logout)
        lay.addWidget(lg_btn)

    def set_title(self, title):
        self.page_title.setText(title)


# ─────────────────────────────────────────────────────────────
#  PAGE METADATA
# ─────────────────────────────────────────────────────────────

PAGE_META = {
    "home":             ("Dashboard",          "🏠", ""),
    "sale":             ("New Sale",           "🧾", "Create a new sales invoice"),
    "returns":          ("Returns",            "🔁", "Process product returns & credit notes"),
    "bill_view":        ("Bill View",          "📋", "Browse and search all invoices"),
    "products":         ("Products",           "📦", "Manage your product catalogue"),
    "purchase_orders":  ("Purchase Orders",    "🛒", "Raise and track supplier POs"),
    "suppliers":        ("Suppliers",          "🚚", "Vendor list and ledger"),
    "low_stock":        ("Low Stock Alerts",   "⚠️",  "Products below reorder level"),
    "customers":        ("Customers",          "👥", "Customer ledger & history"),
    "credit":           ("Credit Management",  "💳", "Credit limits & outstanding dues"),
    "loyalty":          ("Loyalty Program",    "🌟", "Reward frequent buyers"),
    "pl_summary":       ("P & L Summary",      "💰", "Revenue vs Expenses overview"),
    "expenses":         ("Expense Tracking",   "💸", "Log and categorise business expenses"),
    "gst":              ("GST Breakdown",      "🧾", "CGST / SGST / IGST per invoice"),
    "cashflow":         ("Cash Flow Timeline", "📈", "Monthly cash in / out"),
    "day_book":         ("Day Book",           "📊", "Daily cash book summary"),
    "stock_report":     ("Stock Valuation",    "📑", "Current inventory value"),
    "trial_balance":    ("Trial Balance",      "📉", "Debit / Credit ledger"),
    "export":           ("Export Reports",     "📤", "Excel / Tally export for all reports"),
    "company_settings": ("Company Settings",   "🏢", ""),
    "users":            ("Users & Roles",      "👤", "Staff accounts, roles, permissions"),
    "security":         ("Security",           "🔒", "2FA & audit trail"),
    "audit_log":        ("Audit Log",          "🗃️", "Who changed what and when"),
}


# ─────────────────────────────────────────────────────────────
#  DASHBOARD  (main window widget)
# ─────────────────────────────────────────────────────────────

class Dashboard(QWidget):
    """
    Full-feature dashboard for Evo Aura.
    External API is identical to the old Dashboard class:
        Dashboard(db_name, username)
    """

    def __init__(self, db_name: str, username: str = "User"):
        super().__init__()
        self.db_name  = db_name
        self.username = username

        # ── Import helpers from new_claude ────────────────────
        from new_claude import (
            load_company_info, pixmap_from_blob,
            CompanySettings, get_user_otp_data,
            verify_otp, generate_qr, QRDisplay,
        )
        self._load_company_info = load_company_info
        self._pixmap_from_blob  = pixmap_from_blob
        self._CompanySettings   = CompanySettings
        self._get_user_otp_data = get_user_otp_data
        self._verify_otp        = verify_otp
        self._generate_qr       = generate_qr
        self._QRDisplay         = QRDisplay

        company      = load_company_info(db_name)
        company_name = company.get("company_name", "Your Company")
        logo_blob    = company.get("logo") or b""
        logo_pixmap  = pixmap_from_blob(logo_blob)

        self.setWindowTitle("Evo Aura — " + company_name)
        self.showMaximized()
        self.setStyleSheet(f"background:{C_BG};")

        # ── Root: full window horizontal split ────────────────
        # Sidebar occupies a FIXED-width column on the left.
        # Content (topbar + stack) fills the REST — they never overlap.
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Left column — sidebar (fixed width, managed by Sidebar.toggle())
        self.sidebar = Sidebar(on_navigate=self._navigate)
        root.addWidget(self.sidebar)   # stretch = 0 → never grows

        # Right column — topbar on top, page stack below
        content_col = QVBoxLayout()
        content_col.setContentsMargins(0, 0, 0, 0)
        content_col.setSpacing(0)

        self.topbar = TopBar(
            username         = username,
            on_settings      = self._open_settings,
            on_user_security = lambda: self._open_user_security(username),
            on_logout        = self.close,
            on_toggle        = self.sidebar.toggle,
        )
        content_col.addWidget(self.topbar)         # fixed height 60px

        self.stack = QStackedWidget()
        content_col.addWidget(self.stack, 1)       # stretch = 1 → takes rest

        root.addLayout(content_col, 1)             # stretch = 1 → takes rest

        # ── Build pages ───────────────────────────────────────
        self._pages = {}

        # Home page (live data)
        home = HomePage(
            db_name          = db_name,
            company_name     = company_name,
            logo_pixmap      = logo_pixmap,
            username         = username,
            open_billing_cb  = lambda: self._navigate("sale"),
            open_products_cb = lambda: self._navigate("products"),
        )
        self._register_page("home", home)

        # Lazy placeholders for real pages
        self._pages["sale"]     = None
        self._pages["products"] = None

        # All remaining pages → Coming Soon
        for key, meta in PAGE_META.items():
            if key not in self._pages:
                self._register_page(
                    key, ComingSoonPage(meta[1], meta[0], meta[2]))

        # Land on home
        self._navigate("home")

    # ── Page registration ─────────────────────────────────────

    def _register_page(self, key: str, widget: QWidget):
        self._pages[key] = widget
        if widget is not None:
            self.stack.addWidget(widget)

    # ── Navigation ────────────────────────────────────────────

    def _navigate(self, key: str):
        # Special-case pages that have real implementations
        if key == "sale":
            self._open_billing()
            return
        if key == "products":
            self._open_products()
            return
        if key == "company_settings":
            self._open_settings()
            return

        page = self._pages.get(key)
        if page is None:
            return

        self.stack.setCurrentWidget(page)
        meta = PAGE_META.get(key, (key.replace("_", " ").title(), "", ""))
        self.topbar.set_title(meta[0])
        self.sidebar.set_active(key)

        # Always refresh live data when returning to home
        if key == "home" and isinstance(page, HomePage):
            page.refresh()

    # ── Billing page ──────────────────────────────────────────

    def _open_billing(self):
        try:
            from billing_page import BillingPage
        except ImportError:
            QMessageBox.information(
                self, "Coming Soon",
                "The Billing module (billing_page.py) is not yet installed.\n"
                "Please add billing_page.py to the project folder."
            )
            self.sidebar.set_active("home")
            return

        # Re-use existing page if already built this session
        existing = self._pages.get("sale")
        if existing is not None:
            self.stack.setCurrentWidget(existing)
            self.topbar.set_title("New Sale")
            self.sidebar.set_active("sale")
            return

        company = self._load_company_info(self.db_name)
        page    = BillingPage(
            self.db_name,
            company_name = company.get("company_name", ""),
            on_back      = lambda: self._navigate("home"),
        )

        old = self._pages.get("sale")
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()

        self._pages["sale"] = page
        self.stack.addWidget(page)
        self.stack.setCurrentWidget(page)
        self.topbar.set_title("New Sale")
        self.sidebar.set_active("sale")

    # ── Products page ─────────────────────────────────────────

    def _open_products(self):
        from product_page import ProductPage

        # Re-use existing page if already built this session
        existing = self._pages.get("products")
        if existing is not None and isinstance(existing, ProductPage):
            self.stack.setCurrentWidget(existing)
            existing.list_widget.refresh()
            self.topbar.set_title("Products")
            self.sidebar.set_active("products")
            return

        # Update UI immediately so the click feels instant
        self.topbar.set_title("Products")
        self.sidebar.set_active("products")
        QApplication.processEvents()

        company = self._load_company_info(self.db_name)

        def _on_products_back():
            pg = self._pages.get("products")
            if pg is not None and isinstance(pg, ProductPage):
                pg._show_list()
            self.topbar.set_title("Products")
            self.sidebar.set_active("products")

        page = ProductPage(
            self.db_name,
            company_name = company.get("company_name", ""),
            on_back      = _on_products_back,
            current_user = self.username,
        )

        old_pg = self._pages.get("products")
        if old_pg is not None:
            self.stack.removeWidget(old_pg)
            old_pg.deleteLater()

        self._pages["products"] = page
        self.stack.addWidget(page)
        self.stack.setCurrentWidget(page)

    # ── Settings ──────────────────────────────────────────────

    def _open_settings(self):
        self.settings_win = self._CompanySettings(self.db_name)
        self.settings_win.show()

    # ── User security / OTP ───────────────────────────────────

    def _open_user_security(self, username: str):
        otp, ok = QInputDialog.getText(
            self, "Verify Identity",
            "Enter your 6-digit OTP:", QLineEdit.Normal
        )
        if not ok or not otp:
            return
        if len(otp) != 6 or not otp.isdigit():
            QMessageBox.warning(self, "Error", "Enter a valid 6-digit code.")
            return

        secret, recovery_codes = self._get_user_otp_data(self.db_name, username)
        if secret is None:
            QMessageBox.warning(self, "Error", "User not found.")
            return
        if not self._verify_otp(secret, otp):
            QMessageBox.warning(self, "Error", "Invalid OTP ❌")
            return

        qr_path      = self._generate_qr(secret, username)
        self.qr_view = self._QRDisplay(secret, qr_path, recovery_codes)
        self.qr_view.show()