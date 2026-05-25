"""
EvoAura Desktop — PyQt6 port of evoaura_web.jsx
Split layout: left = QStackedWidget (forms), right = CompanyPanel
Views: AskDB → StartupAuth → CompanySettings → Signup → QRDisplay → Login → OTP → Dashboard
"""

import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QStackedWidget,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTextEdit, QComboBox, QCheckBox, QFileDialog, QFrame,
    QSizePolicy, QScrollArea, QGridLayout, QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    QSize, QPoint, pyqtSignal, QObject,
)
from PyQt6.QtGui import (
    QFont, QColor, QPalette, QPixmap, QLinearGradient,
    QPainter, QBrush, QPen, QFontDatabase, QIcon,
    QRadialGradient, QImage,
)

# ─────────────────────────────────────────────────────────────
#  DESIGN TOKENS
# ─────────────────────────────────────────────────────────────
C = {
    "bg_dark":   "#0f1222",
    "bg_mid":    "#16213e",
    "bg_panel":  "#0f0c29",
    "accent":    "#e94560",
    "accent2":   "#f5a623",
    "blue":      "#2980b9",
    "success":   "#27ae60",
    "glass":     "rgba(255,255,255,0.06)",
    "border":    "rgba(255,255,255,0.12)",
    "text":      "#f0f4f8",
    "text2":     "#9eafc2",
    "text3":     "#556070",
    "input_bg":  "#1e2540",
    "card_bg":   "#1a2035",
}

STYLESHEET = f"""
QWidget {{
    background-color: transparent;
    color: {C['text']};
    font-family: 'Segoe UI', 'Arial', sans-serif;
    font-size: 13px;
}}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{
    background: {C['bg_dark']}; width: 6px; border-radius: 3px;
}}
QScrollBar::handle:vertical {{
    background: {C['text3']}; border-radius: 3px; min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
"""

# ─────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────
def make_font(size=13, weight=QFont.Weight.Normal, mono=False):
    f = QFont("JetBrains Mono" if mono else "Segoe UI", size)
    f.setWeight(weight)
    return f

def label(text, size=13, color=C["text"], weight=QFont.Weight.Normal, align=Qt.AlignmentFlag.AlignLeft):
    lbl = QLabel(text)
    lbl.setFont(make_font(size, weight))
    lbl.setStyleSheet(f"color: {color}; background: transparent;")
    lbl.setAlignment(align)
    lbl.setWordWrap(True)
    return lbl

def spacer(h=1):
    s = QWidget()
    s.setFixedHeight(h)
    s.setStyleSheet("background: transparent;")
    return s

def hdivider():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(f"color: {C['border']}; background: {C['border']}; max-height: 1px;")
    return line

# ─────────────────────────────────────────────────────────────
#  TOAST
# ─────────────────────────────────────────────────────────────
class Toast(QLabel):
    def __init__(self, message, kind="info", parent=None):
        super().__init__(parent)
        colors = {
            "success": ("#27ae60", "✓"),
            "error":   ("#e94560", "✕"),
            "info":    ("#2980b9", "ℹ"),
        }
        color, icon = colors.get(kind, colors["info"])
        self.setText(f"{icon}  {message}")
        self.setFont(make_font(12))
        self.setStyleSheet(f"""
            QLabel {{
                background: rgba(20,28,50,0.96);
                border: 1px solid {color};
                border-radius: 10px;
                padding: 12px 20px;
                color: {C['text']};
            }}
        """)
        self.setFixedWidth(320)
        self.adjustSize()
        if parent:
            self.move(parent.width() - 340, 20)
            self.show()
        QTimer.singleShot(3200, self.deleteLater)

# ─────────────────────────────────────────────────────────────
#  STYLED INPUT
# ─────────────────────────────────────────────────────────────
class StyledInput(QWidget):
    def __init__(self, label_text="", icon="", placeholder="",
                 is_password=False, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        vlay = QVBoxLayout(self)
        vlay.setContentsMargins(0, 0, 0, 0)
        vlay.setSpacing(5)

        if label_text:
            lbl = QLabel(label_text.upper())
            lbl.setFont(make_font(10, QFont.Weight.DemiBold))
            lbl.setStyleSheet(f"color: {C['text2']}; letter-spacing: 1px; background: transparent;")
            vlay.addWidget(lbl)
            self._lbl = lbl
        else:
            self._lbl = None

        row = QWidget()
        row.setStyleSheet(f"""
            QWidget {{
                background: {C['input_bg']};
                border: 1.5px solid #2a3555;
                border-radius: 10px;
            }}
        """)
        rlay = QHBoxLayout(row)
        rlay.setContentsMargins(12, 0, 8, 0)
        rlay.setSpacing(6)

        if icon:
            ic = QLabel(icon)
            ic.setFont(make_font(16))
            ic.setStyleSheet("background: transparent; border: none;")
            ic.setFixedWidth(26)
            rlay.addWidget(ic)

        self.field = QLineEdit()
        self.field.setPlaceholderText(placeholder)
        self.field.setFont(make_font(13))
        if is_password:
            self.field.setEchoMode(QLineEdit.EchoMode.Password)
        self.field.setStyleSheet(f"""
            QLineEdit {{
                background: transparent;
                border: none;
                color: {C['text']};
                padding: 11px 4px;
                min-height: 18px;
            }}
            QLineEdit::placeholder {{ color: {C['text3']}; }}
        """)
        rlay.addWidget(self.field)
        vlay.addWidget(row)

        self._row = row
        self.field.focusInEvent = self._on_focus_in
        self.field.focusOutEvent = self._on_focus_out

    def _on_focus_in(self, ev):
        self._row.setStyleSheet(f"""
            QWidget {{
                background: {C['input_bg']};
                border: 1.5px solid {C['accent']};
                border-radius: 10px;
            }}
        """)
        if self._lbl:
            self._lbl.setStyleSheet(f"color: {C['accent']}; letter-spacing: 1px; background: transparent;")
        QLineEdit.focusInEvent(self.field, ev)

    def _on_focus_out(self, ev):
        self._row.setStyleSheet(f"""
            QWidget {{
                background: {C['input_bg']};
                border: 1.5px solid #2a3555;
                border-radius: 10px;
            }}
        """)
        if self._lbl:
            self._lbl.setStyleSheet(f"color: {C['text2']}; letter-spacing: 1px; background: transparent;")
        QLineEdit.focusOutEvent(self.field, ev)

    def text(self):
        return self.field.text()

    def set_echo_normal(self, show):
        self.field.setEchoMode(
            QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password
        )

# ─────────────────────────────────────────────────────────────
#  GRADIENT BUTTON
# ─────────────────────────────────────────────────────────────
class GradBtn(QPushButton):
    GRADIENTS = {
        "primary":   ("e94560", "c0392b"),
        "secondary": ("2980b9", "1a5276"),
        "success":   ("27ae60", "1e8449"),
    }
    def __init__(self, text, variant="primary", full_width=False, small=False, parent=None):
        super().__init__(text, parent)
        c1, c2 = self.GRADIENTS.get(variant, self.GRADIENTS["primary"])
        pad = "7px 16px" if small else "11px 24px"
        fsize = 12 if small else 14
        w = "100%" if full_width else "auto"
        self.setFont(make_font(fsize, QFont.Weight.DemiBold))
        if full_width:
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #{c1}, stop:1 #{c2});
                border: none;
                border-radius: 10px;
                color: white;
                padding: {pad};
                font-weight: 600;
                letter-spacing: 0.3px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #{c2}, stop:1 #{c1});
                padding-bottom: {"9px" if not small else "5px"};
            }}
            QPushButton:pressed {{
                opacity: 0.85;
            }}
            QPushButton:disabled {{
                opacity: 0.55;
            }}
        """)

# ─────────────────────────────────────────────────────────────
#  RIGHT PANEL — Company branding
# ─────────────────────────────────────────────────────────────
class CompanyPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(f"background: {C['bg_panel']};")

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")

        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        vlay = QVBoxLayout(inner)
        vlay.setContentsMargins(40, 50, 40, 40)
        vlay.setSpacing(0)

        # Brand badge
        badge = QLabel("⚡  EVO AURA")
        badge.setFont(make_font(13, QFont.Weight.Bold))
        badge.setStyleSheet(f"""
            color: {C['accent']};
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 20px;
            padding: 6px 18px;
            letter-spacing: 2px;
        """)
        badge.setFixedWidth(160)
        vlay.addWidget(badge)
        vlay.addWidget(spacer(28))

        # Headline
        h1 = QLabel("The future of\nbusiness management")
        h1.setFont(make_font(26, QFont.Weight.Bold))
        h1.setStyleSheet(f"color: {C['text']}; background: transparent;")
        h1.setWordWrap(True)
        vlay.addWidget(h1)
        vlay.addWidget(spacer(14))

        desc = label(
            "EvoAura brings together secure authentication, real-time analytics, "
            "and powerful company tooling — all in one elegant platform built for modern teams.",
            size=13, color=C["text2"]
        )
        vlay.addWidget(desc)
        vlay.addWidget(spacer(32))

        # Feature cards
        features = [
            ("🔐", "Bank-grade Security", "End-to-end encrypted 2FA with TOTP authentication"),
            ("⚡", "Lightning Fast",       "Sub-second response for all business operations"),
            ("📊", "Smart Dashboard",      "Real-time insights and business intelligence tools"),
            ("🏢", "Multi-tenant",         "Manage multiple companies from a single platform"),
        ]
        for icon, title, desc_text in features:
            card = QWidget()
            card.setStyleSheet(f"""
                QWidget {{
                    background: rgba(255,255,255,0.04);
                    border: 1px solid rgba(255,255,255,0.10);
                    border-radius: 10px;
                }}
            """)
            clay = QHBoxLayout(card)
            clay.setContentsMargins(14, 12, 14, 12)
            clay.setSpacing(12)

            ic = QLabel(icon)
            ic.setFont(make_font(20))
            ic.setStyleSheet("background: transparent; border: none;")
            ic.setFixedWidth(30)
            clay.addWidget(ic, alignment=Qt.AlignmentFlag.AlignTop)

            txt = QWidget()
            txt.setStyleSheet("background: transparent; border: none;")
            tlay = QVBoxLayout(txt)
            tlay.setContentsMargins(0, 0, 0, 0)
            tlay.setSpacing(2)
            tlay.addWidget(label(title, size=12, weight=QFont.Weight.DemiBold))
            tlay.addWidget(label(desc_text, size=11, color=C["text2"]))
            clay.addWidget(txt)

            vlay.addWidget(card)
            vlay.addWidget(spacer(10))

        vlay.addStretch()

        # Footer links
        foot = QHBoxLayout()
        foot.setSpacing(16)
        for lnk in ["Privacy Policy", "Terms of Service", "Support"]:
            btn = QPushButton(lnk)
            btn.setStyleSheet(f"""
                QPushButton {{
                    color: {C['text3']}; background: transparent;
                    border: none; font-size: 11px;
                    text-decoration: underline;
                }}
                QPushButton:hover {{ color: {C['accent']}; }}
            """)
            foot.addWidget(btn)
        foot.addStretch()
        vlay.addLayout(foot)

        scroll.setWidget(inner)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(scroll)

# ─────────────────────────────────────────────────────────────
#  VIEW BASE — dark left panel
# ─────────────────────────────────────────────────────────────
class LeftView(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet(f"background: {C['bg_mid']}; border: none;")
        self._inner = QWidget()
        self._inner.setStyleSheet(f"background: {C['bg_mid']};")
        self._vlay = QVBoxLayout(self._inner)
        self._vlay.setContentsMargins(52, 48, 52, 48)
        self._vlay.setSpacing(0)
        self.setWidget(self._inner)
        self.setMinimumWidth(360)

    def lay(self):
        return self._vlay

# ─────────────────────────────────────────────────────────────
#  VIEW 1 — AskDBName
# ─────────────────────────────────────────────────────────────
class AskDBView(LeftView):
    on_next = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = self.lay()

        # Step indicator
        step_row = QHBoxLayout()
        step_row.setSpacing(8)
        for n in range(1, 4):
            dot = QLabel(str(n))
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            dot.setFixedSize(28, 28)
            dot.setFont(make_font(11, QFont.Weight.Bold))
            if n == 1:
                dot.setStyleSheet(f"background: {C['accent']}; border-radius: 14px; color: white;")
            else:
                dot.setStyleSheet(f"background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15); border-radius: 14px; color: {C['text3']};")
            step_row.addWidget(dot)
            if n < 3:
                line = QFrame()
                line.setFrameShape(QFrame.Shape.HLine)
                line.setFixedWidth(28)
                line.setStyleSheet(f"color: rgba(255,255,255,0.12); background: rgba(255,255,255,0.12); max-height:1px;")
                step_row.addWidget(line)
        step_row.addStretch()
        lay.addLayout(step_row)
        lay.addWidget(spacer(32))

        lay.addWidget(label("Set up your workspace", size=22, weight=QFont.Weight.Bold))
        lay.addWidget(spacer(8))
        lay.addWidget(label(
            "Enter your company name to create a secure database.\nThis becomes your workspace identifier.",
            size=13, color=C["text2"]
        ))
        lay.addWidget(spacer(32))

        self._inp = StyledInput("Company Name", "🏢", "e.g. TechCorp, My Shop, Acme")
        lay.addWidget(self._inp)
        lay.addWidget(spacer(8))

        self._hint = label("", size=11, color=C["text3"])
        lay.addWidget(self._hint)
        self._inp.field.textChanged.connect(self._on_name_change)

        lay.addWidget(spacer(28))

        btn = GradBtn("Continue →", full_width=True)
        btn.clicked.connect(self._submit)
        lay.addWidget(btn)
        lay.addStretch()

    def _on_name_change(self, text):
        clean = text.strip().replace(" ", "_")
        if clean:
            self._hint.setText(f"Database file:  {clean}.db")
        else:
            self._hint.setText("")

    def _submit(self):
        name = self._inp.text().strip().replace(" ", "_")
        if not name:
            return
        db = name if name.endswith(".db") else f"{name}.db"
        self.on_next.emit(db)

# ─────────────────────────────────────────────────────────────
#  VIEW 2 — StartupAuth
# ─────────────────────────────────────────────────────────────
class StartupAuthView(LeftView):
    on_success = pyqtSignal()
    show_toast  = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._db_name = ""
        lay = self.lay()

        icon_lbl = QLabel("🔐")
        icon_lbl.setFont(make_font(28))
        icon_lbl.setStyleSheet(f"""
            background: rgba(233,69,96,0.10);
            border: 2px solid rgba(233,69,96,0.30);
            border-radius: 28px;
        """)
        icon_lbl.setFixedSize(56, 56)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon_lbl)
        lay.addWidget(spacer(22))

        lay.addWidget(label("Security Verification", size=22, weight=QFont.Weight.Bold))
        lay.addWidget(spacer(8))
        self._desc = label("Enter your 6-digit master TOTP code to authorize creation of the database.", size=13, color=C["text2"])
        lay.addWidget(self._desc)
        lay.addWidget(spacer(30))

        self._code = StyledInput("Master Setup Code", "🔑", "6-digit TOTP code", is_password=True)
        lay.addWidget(self._code)
        lay.addWidget(spacer(28))

        btn = GradBtn("Verify & Create Database", full_width=True)
        btn.clicked.connect(self._verify)
        lay.addWidget(btn)
        lay.addWidget(spacer(16))

        lay.addWidget(label("This code comes from your authenticator app linked to the master secret key.",
                             size=11, color=C["text3"], align=Qt.AlignmentFlag.AlignCenter))
        lay.addStretch()

    def set_db_name(self, name):
        self._db_name = name
        self._desc.setText(
            f"Enter your 6-digit master TOTP code to authorize creation of  {name}"
        )

    def _verify(self):
        code = self._code.text().strip()
        if len(code) == 6:
            self.show_toast.emit("Database created successfully!", "success")
            QTimer.singleShot(500, self.on_success.emit)
        else:
            self.show_toast.emit("Invalid master code. Please try again.", "error")

# ─────────────────────────────────────────────────────────────
#  VIEW 3 — CompanySettings
# ─────────────────────────────────────────────────────────────
class CompanySettingsView(LeftView):
    on_save    = pyqtSignal()
    show_toast = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = self.lay()

        lay.addWidget(label("🏢  Company Settings", size=22, weight=QFont.Weight.Bold))
        lay.addWidget(spacer(6))
        lay.addWidget(label("Configure your company profile and branding", size=13, color=C["text2"]))
        lay.addWidget(spacer(24))

        # Logo upload card
        logo_card = QWidget()
        logo_card.setStyleSheet(f"""
            QWidget {{
                background: rgba(255,255,255,0.03);
                border: 1.5px dashed rgba(255,255,255,0.12);
                border-radius: 12px;
            }}
        """)
        lc_lay = QHBoxLayout(logo_card)
        lc_lay.setContentsMargins(16, 16, 16, 16)
        lc_lay.setSpacing(16)

        self._logo_lbl = QLabel("🏢")
        self._logo_lbl.setFont(make_font(26))
        self._logo_lbl.setFixedSize(72, 72)
        self._logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._logo_lbl.setStyleSheet(f"""
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 8px;
        """)
        lc_lay.addWidget(self._logo_lbl)

        btn_col = QVBoxLayout()
        btn_col.setSpacing(8)
        btn_col.addWidget(label("Company Logo", size=12, weight=QFont.Weight.DemiBold))
        btn_row = QHBoxLayout()
        up_btn = GradBtn("Upload", "secondary", small=True)
        up_btn.clicked.connect(self._upload_logo)
        btn_row.addWidget(up_btn)
        btn_row.addStretch()
        btn_col.addLayout(btn_row)
        lc_lay.addLayout(btn_col)
        lay.addWidget(logo_card)
        lay.addWidget(spacer(20))

        self._cname  = StyledInput("Company Name",   "🏢", "Your company name")
        self._phone  = StyledInput("Phone",          "📞", "+91 98765 43210")
        self._addr   = StyledInput("Address",        "📍", "123 Business St, City")
        self._gst    = StyledInput("GST Number",     "🧾", "22AAAAA0000A1Z5")
        for w in [self._cname, self._phone, self._addr, self._gst]:
            lay.addWidget(w)
            lay.addWidget(spacer(12))

        # Footer textarea
        lay.addWidget(label("FOOTER MESSAGE", size=10, color=C["text2"]))
        lay.addWidget(spacer(5))
        self._footer = QTextEdit()
        self._footer.setPlaceholderText("Invoice footer, terms, or description...")
        self._footer.setMaximumHeight(80)
        self._footer.setFont(make_font(13))
        self._footer.setStyleSheet(f"""
            QTextEdit {{
                background: {C['input_bg']};
                border: 1.5px solid #2a3555;
                border-radius: 10px;
                padding: 10px 14px;
                color: {C['text']};
            }}
        """)
        lay.addWidget(self._footer)
        lay.addWidget(spacer(24))

        btn = GradBtn("Save Settings", full_width=True)
        btn.clicked.connect(self._save)
        lay.addWidget(btn)
        lay.addStretch()

    def set_db_name(self, db_name):
        self._cname.field.setText(db_name.replace(".db", "").replace("_", " "))

    def _upload_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Logo", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if path:
            pix = QPixmap(path).scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                        Qt.TransformationMode.SmoothTransformation)
            self._logo_lbl.setPixmap(pix)
            self._logo_lbl.setText("")

    def _save(self):
        self.show_toast.emit("Company settings saved!", "success")
        QTimer.singleShot(500, self.on_save.emit)

# ─────────────────────────────────────────────────────────────
#  VIEW 4 — Signup
# ─────────────────────────────────────────────────────────────
class SignupView(LeftView):
    on_success       = pyqtSignal(str)   # emits username
    on_switch_login  = pyqtSignal()
    show_toast       = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = self.lay()

        lay.addWidget(label("Create Account", size=22, weight=QFont.Weight.Bold))
        lay.addWidget(spacer(6))
        self._ws_lbl = label("", size=13, color=C["text2"])
        lay.addWidget(self._ws_lbl)
        lay.addWidget(spacer(28))

        self._uname   = StyledInput("Username",         "👤", "Choose a username")
        self._pw      = StyledInput("Password",         "🔒", "Create a strong password",   is_password=True)
        self._cpw     = StyledInput("Confirm Password", "🔒", "Repeat your password",        is_password=True)
        self._master  = StyledInput("Master Setup Code","🛡️", "6-digit TOTP code",           is_password=True)

        for w in [self._uname, self._pw, self._cpw]:
            lay.addWidget(w)
            lay.addWidget(spacer(12))

        # Strength bar
        self._strength_lbl = label("", size=11, color=C["text3"])
        lay.addWidget(self._strength_lbl)
        self._bar_bg = QWidget()
        self._bar_bg.setFixedHeight(4)
        self._bar_bg.setStyleSheet("background: rgba(255,255,255,0.08); border-radius: 2px;")
        self._bar = QWidget(self._bar_bg)
        self._bar.setFixedHeight(4)
        self._bar.setStyleSheet(f"background: {C['accent']}; border-radius: 2px;")
        self._bar.setFixedWidth(0)
        lay.addWidget(self._bar_bg)
        self._pw.field.textChanged.connect(self._update_strength)
        lay.addWidget(spacer(10))

        show_cb = QCheckBox("Show passwords")
        show_cb.setStyleSheet(f"color: {C['text2']}; background: transparent;")
        show_cb.toggled.connect(self._toggle_pw)
        lay.addWidget(show_cb)
        lay.addWidget(spacer(10))
        lay.addWidget(hdivider())
        lay.addWidget(spacer(10))
        lay.addWidget(self._master)
        lay.addWidget(spacer(24))

        btn = GradBtn("Create Account", full_width=True)
        btn.clicked.connect(self._create)
        lay.addWidget(btn)
        lay.addWidget(spacer(20))

        foot = QHBoxLayout()
        foot.addStretch()
        foot.addWidget(label("Already have an account?  ", size=12, color=C["text2"]))
        sign_in = QPushButton("Sign in →")
        sign_in.setStyleSheet(f"color: {C['accent']}; background: transparent; border: none; font-size: 12px; font-weight: 600;")
        sign_in.clicked.connect(self.on_switch_login.emit)
        foot.addWidget(sign_in)
        foot.addStretch()
        lay.addLayout(foot)
        lay.addStretch()

    def set_db_name(self, db):
        self._ws_lbl.setText(f"Joining workspace:  {db}")

    def _update_strength(self, text):
        n = len(text)
        if n == 0:
            self._strength_lbl.setText("")
            self._bar.setFixedWidth(0)
            return
        if n > 10:
            col, txt = C["success"], "Strong"
        elif n > 6:
            col, txt = C["accent2"], "Medium"
        else:
            col, txt = C["accent"], "Weak"
        self._strength_lbl.setText(f"Password strength:  {txt}")
        self._bar.setStyleSheet(f"background: {col}; border-radius: 2px;")
        pct = min(100, n * 9)
        self._bar.setFixedWidth(int(self._bar_bg.width() * pct / 100))

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._update_strength(self._pw.text())

    def _toggle_pw(self, checked):
        for w in [self._pw, self._cpw]:
            w.set_echo_normal(checked)

    def _create(self):
        u  = self._uname.text().strip()
        pw = self._pw.text()
        cp = self._cpw.text()
        ms = self._master.text().strip()
        if not all([u, pw, cp, ms]):
            self.show_toast.emit("Please fill in all fields.", "error"); return
        if pw != cp:
            self.show_toast.emit("Passwords do not match.", "error"); return
        if len(ms) != 6:
            self.show_toast.emit("Master code must be 6 digits.", "error"); return
        self.show_toast.emit("Account created! Set up your 2FA now.", "success")
        QTimer.singleShot(600, lambda: self.on_success.emit(u))

# ─────────────────────────────────────────────────────────────
#  VIEW 5 — QR Display
# ─────────────────────────────────────────────────────────────
class QRDisplayView(LeftView):
    on_done = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = self.lay()

        lay.addWidget(label("Scan QR Code", size=22, weight=QFont.Weight.Bold,
                             align=Qt.AlignmentFlag.AlignCenter))
        lay.addWidget(spacer(6))
        self._sub = label("", size=13, color=C["text2"], align=Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._sub)
        lay.addWidget(spacer(28))

        # QR placeholder
        qr_box = QLabel()
        qr_box.setFixedSize(180, 180)
        qr_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr_box.setText("[ QR Code ]")
        qr_box.setFont(make_font(12))
        qr_box.setStyleSheet(f"""
            background: white;
            border-radius: 12px;
            color: #333;
            font-weight: 600;
        """)
        lay.addWidget(qr_box, alignment=Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(spacer(20))

        # Secret key
        self._secret_lbl = QLabel()
        self._secret_lbl.setFont(make_font(13, mono=True))
        self._secret_lbl.setStyleSheet(f"""
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 8px;
            padding: 10px 16px;
            color: {C['accent']};
            letter-spacing: 2px;
        """)
        self._secret_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._secret_lbl)
        lay.addWidget(spacer(24))

        lay.addWidget(label("Recovery Codes", size=12, weight=QFont.Weight.DemiBold))
        lay.addWidget(spacer(8))

        self._codes_widget = QWidget()
        self._codes_widget.setStyleSheet("background: transparent;")
        self._codes_layout = QGridLayout(self._codes_widget)
        self._codes_layout.setSpacing(8)
        lay.addWidget(self._codes_widget)
        lay.addWidget(spacer(28))

        btn = GradBtn("I've saved my codes — Continue", "success", full_width=True)
        btn.clicked.connect(self.on_done.emit)
        lay.addWidget(btn)
        lay.addStretch()

    def setup(self, username, secret, codes):
        self._sub.setText(f"Scan this QR with your authenticator app, {username}")
        self._secret_lbl.setText(secret or "JBSWY3DPEHPK3PXP")
        # Clear old codes
        while self._codes_layout.count():
            item = self._codes_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for i, code in enumerate(codes or []):
            lbl = QLabel(code)
            lbl.setFont(make_font(11, mono=True))
            lbl.setStyleSheet(f"""
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.10);
                border-radius: 6px;
                padding: 6px 12px;
                color: {C['text']};
            """)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._codes_layout.addWidget(lbl, i // 2, i % 2)

# ─────────────────────────────────────────────────────────────
#  VIEW 6 — Login
# ─────────────────────────────────────────────────────────────
class LoginView(LeftView):
    on_success      = pyqtSignal(str)
    on_switch_signup = pyqtSignal()
    show_toast      = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._users = []
        lay = self.lay()

        badge = QLabel("WELCOME BACK")
        badge.setFont(make_font(10, QFont.Weight.Bold))
        badge.setStyleSheet(f"""
            color: {C['accent']};
            background: rgba(233,69,96,0.10);
            border: 1px solid rgba(233,69,96,0.25);
            border-radius: 14px;
            padding: 5px 14px;
            letter-spacing: 2px;
        """)
        badge.setFixedWidth(140)
        lay.addWidget(badge)
        lay.addWidget(spacer(18))

        lay.addWidget(label("Sign In", size=26, weight=QFont.Weight.Bold))
        lay.addWidget(spacer(6))
        self._ws_lbl = label("", size=13, color=C["text2"])
        lay.addWidget(self._ws_lbl)
        lay.addWidget(spacer(28))

        # Username dropdown
        self._uname_lbl = QLabel("USERNAME")
        self._uname_lbl.setFont(make_font(10, QFont.Weight.DemiBold))
        self._uname_lbl.setStyleSheet(f"color: {C['text2']}; letter-spacing: 1px; background: transparent;")
        lay.addWidget(self._uname_lbl)
        lay.addWidget(spacer(5))
        self._combo = QComboBox()
        self._combo.setFont(make_font(13))
        self._combo.setStyleSheet(f"""
            QComboBox {{
                background: {C['input_bg']};
                border: 1.5px solid #2a3555;
                border-radius: 10px;
                padding: 10px 14px;
                color: {C['text']};
                min-height: 20px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 28px;
            }}
            QComboBox QAbstractItemView {{
                background: {C['bg_mid']};
                border: 1px solid {C['border']};
                color: {C['text']};
                selection-background-color: rgba(233,69,96,0.25);
            }}
        """)
        lay.addWidget(self._combo)
        lay.addWidget(spacer(14))

        self._pw = StyledInput("Password", "🔒", "Enter your password", is_password=True)
        lay.addWidget(self._pw)
        lay.addWidget(spacer(18))

        # 2FA notice
        notice = QWidget()
        notice.setStyleSheet(f"""
            QWidget {{
                background: rgba(41,128,185,0.10);
                border: 1px solid rgba(41,128,185,0.25);
                border-radius: 10px;
            }}
        """)
        nlay = QHBoxLayout(notice)
        nlay.setContentsMargins(14, 10, 14, 10)
        nlay.setSpacing(10)
        nlay.addWidget(label("📱", size=16))
        nlay.addWidget(label("A 2FA code from your authenticator app will be required after login.",
                              size=11, color="#87ceeb"))
        lay.addWidget(notice)
        lay.addWidget(spacer(24))

        btn = GradBtn("Sign In", full_width=True)
        btn.clicked.connect(self._login)
        lay.addWidget(btn)
        lay.addWidget(spacer(20))

        foot = QHBoxLayout()
        foot.addStretch()
        foot.addWidget(label("New user?  ", size=12, color=C["text2"]))
        new_btn = QPushButton("Create account →")
        new_btn.setStyleSheet(f"color: {C['accent']}; background: transparent; border: none; font-size: 12px; font-weight: 600;")
        new_btn.clicked.connect(self.on_switch_signup.emit)
        foot.addWidget(new_btn)
        foot.addStretch()
        lay.addLayout(foot)
        lay.addStretch()

    def set_db_name(self, db):
        self._ws_lbl.setText(f"Workspace:  {db}")

    def set_users(self, users):
        self._users = users
        self._combo.clear()
        self._combo.addItem("Select username")
        for u in users:
            self._combo.addItem(u)

    def _login(self):
        u = self._combo.currentText()
        pw = self._pw.text()
        if u == "Select username" or not pw:
            self.show_toast.emit("Please enter username and password.", "error"); return
        self.show_toast.emit("Login successful! Welcome back.", "success")
        QTimer.singleShot(600, lambda: self.on_success.emit(u))

# ─────────────────────────────────────────────────────────────
#  VIEW 7 — OTP
# ─────────────────────────────────────────────────────────────
class OTPView(LeftView):
    on_success = pyqtSignal()
    show_toast = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._username = ""
        lay = self.lay()

        shield = QLabel("🛡️")
        shield.setFont(make_font(30))
        shield.setFixedSize(72, 72)
        shield.setAlignment(Qt.AlignmentFlag.AlignCenter)
        shield.setStyleSheet(f"""
            background: rgba(233,69,96,0.10);
            border: 2px solid rgba(233,69,96,0.30);
            border-radius: 36px;
        """)
        lay.addWidget(shield, alignment=Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(spacer(22))

        lay.addWidget(label("Two-Factor Auth", size=22, weight=QFont.Weight.Bold,
                             align=Qt.AlignmentFlag.AlignCenter))
        lay.addWidget(spacer(8))
        self._desc = label("", size=13, color=C["text2"], align=Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._desc)
        lay.addWidget(spacer(32))

        # 6 digit boxes
        box_row = QHBoxLayout()
        box_row.setSpacing(10)
        box_row.addStretch()
        self._boxes = []
        for i in range(6):
            inp = QLineEdit()
            inp.setMaxLength(1)
            inp.setFixedSize(46, 52)
            inp.setAlignment(Qt.AlignmentFlag.AlignCenter)
            inp.setFont(make_font(20, QFont.Weight.Bold, mono=True))
            inp.setStyleSheet(f"""
                QLineEdit {{
                    background: {C['input_bg']};
                    border: 1.5px solid #2a3555;
                    border-radius: 10px;
                    color: {C['text']};
                }}
                QLineEdit:focus {{
                    border: 1.5px solid {C['accent']};
                }}
            """)
            inp.textChanged.connect(lambda t, idx=i: self._advance(idx, t))
            self._boxes.append(inp)
            box_row.addWidget(inp)
        box_row.addStretch()
        lay.addLayout(box_row)
        lay.addWidget(spacer(28))

        btn = GradBtn("Verify Code", full_width=True)
        btn.clicked.connect(self._verify)
        lay.addWidget(btn)
        lay.addWidget(spacer(16))

        recover = QPushButton("Lost your device?  Use a recovery code")
        recover.setStyleSheet(f"color: {C['text3']}; background: transparent; border: none; font-size: 11px;")
        lay.addWidget(recover, alignment=Qt.AlignmentFlag.AlignCenter)
        lay.addStretch()

    def set_username(self, u):
        self._username = u
        self._desc.setText(f"Open your authenticator app and enter\nthe 6-digit code for  {u}")

    def _advance(self, idx, text):
        if text and idx < 5:
            self._boxes[idx + 1].setFocus()

    def _verify(self):
        code = "".join(b.text() for b in self._boxes)
        if len(code) < 6:
            self.show_toast.emit("Enter the complete 6-digit code.", "error"); return
        self.show_toast.emit(f"Welcome, {self._username}! 🎉", "success")
        QTimer.singleShot(600, self.on_success.emit)

# ─────────────────────────────────────────────────────────────
#  VIEW 8 — Dashboard (full width)
# ─────────────────────────────────────────────────────────────
class DashboardView(QWidget):
    on_logout = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._username = ""
        self._db_name  = ""
        self.setStyleSheet(f"background: {C['bg_dark']};")

        main_lay = QVBoxLayout(self)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # Navbar
        nav = QWidget()
        nav.setFixedHeight(58)
        nav.setStyleSheet(f"""
            background: rgba(255,255,255,0.04);
            border-bottom: 1px solid rgba(255,255,255,0.10);
        """)
        nlay = QHBoxLayout(nav)
        nlay.setContentsMargins(32, 0, 32, 0)
        nlay.setSpacing(12)

        brand = QLabel("⚡  EVO AURA")
        brand.setFont(make_font(14, QFont.Weight.Bold))
        brand.setStyleSheet(f"color: {C['accent']}; background: transparent; letter-spacing: 2px;")
        nlay.addWidget(brand)

        self._db_badge = QLabel()
        self._db_badge.setFont(make_font(11))
        self._db_badge.setStyleSheet(f"""
            color: {C['accent']};
            background: rgba(233,69,96,0.12);
            border: 1px solid rgba(233,69,96,0.30);
            border-radius: 12px;
            padding: 3px 12px;
        """)
        nlay.addWidget(self._db_badge)
        nlay.addStretch()

        self._avatar = QLabel("U")
        self._avatar.setFixedSize(36, 36)
        self._avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._avatar.setFont(make_font(13, QFont.Weight.Bold))
        self._avatar.setStyleSheet(f"""
            background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 #e94560, stop:1 #c0392b);
            border-radius: 18px;
            color: white;
        """)
        nlay.addWidget(self._avatar)

        self._user_lbl = label("", size=13, color=C["text2"])
        nlay.addWidget(self._user_lbl)

        logout_btn = QPushButton("Sign Out")
        logout_btn.setFont(make_font(11))
        logout_btn.setStyleSheet(f"""
            QPushButton {{
                color: {C['accent']};
                background: transparent;
                border: 1px solid rgba(233,69,96,0.30);
                border-radius: 6px;
                padding: 5px 14px;
            }}
            QPushButton:hover {{
                background: rgba(233,69,96,0.12);
            }}
        """)
        logout_btn.clicked.connect(self.on_logout.emit)
        nlay.addWidget(logout_btn)
        main_lay.addWidget(nav)

        # Scrollable content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        clay = QVBoxLayout(content)
        clay.setContentsMargins(40, 36, 40, 40)
        clay.setSpacing(0)

        # Welcome header
        self._welcome = QLabel()
        self._welcome.setFont(make_font(24, QFont.Weight.Bold))
        self._welcome.setStyleSheet(f"color: {C['text']}; background: transparent;")
        clay.addWidget(self._welcome)
        clay.addWidget(spacer(6))
        clay.addWidget(label("Your workspace is secure and running smoothly.", size=13, color=C["text2"]))
        clay.addWidget(spacer(32))

        # Stats grid
        stats = [
            ("👥", "12",    "Users",           "+3 this week"),
            ("⚡", "847",   "Sessions",         "↑ 12% vs last month"),
            ("🛡️", "0",    "Security Events",  "All clear"),
            ("📈", "99.9%", "Uptime",           "Last 30 days"),
        ]
        grid = QWidget()
        grid.setStyleSheet("background: transparent;")
        glay = QGridLayout(grid)
        glay.setSpacing(16)
        for i, (icon, val, lbl_txt, change) in enumerate(stats):
            card = QWidget()
            card.setStyleSheet(f"""
                QWidget {{
                    background: rgba(255,255,255,0.04);
                    border: 1px solid rgba(255,255,255,0.10);
                    border-radius: 14px;
                    padding: 4px;
                }}
            """)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(20, 18, 20, 18)
            cl.setSpacing(4)
            cl.addWidget(label(icon, size=22))
            cl.addWidget(label(val, size=28, weight=QFont.Weight.Bold))
            cl.addWidget(label(lbl_txt, size=11, color=C["text3"]))
            cl.addWidget(label(change, size=11, color=C["success"]))
            glay.addWidget(card, i // 2, i % 2)
        clay.addWidget(grid)
        clay.addWidget(spacer(32))

        # Quick actions
        clay.addWidget(label("Quick Actions", size=14, weight=QFont.Weight.DemiBold))
        clay.addWidget(spacer(14))
        actions_row = QHBoxLayout()
        actions_row.setSpacing(14)
        for a_icon, a_title, a_desc in [
            ("👥", "Manage Users",      "Add, edit, or remove users"),
            ("🏢", "Company Settings",  "Update company profile"),
            ("🔐", "Security Log",      "View auth events"),
            ("📤", "Export Data",       "Download reports"),
        ]:
            ac = QWidget()
            ac.setStyleSheet(f"""
                QWidget {{
                    background: rgba(255,255,255,0.04);
                    border: 1px solid rgba(255,255,255,0.10);
                    border-radius: 12px;
                }}
                QWidget:hover {{
                    border: 1px solid rgba(233,69,96,0.35);
                    background: rgba(233,69,96,0.06);
                }}
            """)
            al = QVBoxLayout(ac)
            al.setContentsMargins(18, 16, 18, 16)
            al.setSpacing(6)
            al.addWidget(label(a_icon, size=22))
            al.addWidget(label(a_title, size=12, weight=QFont.Weight.DemiBold))
            al.addWidget(label(a_desc, size=11, color=C["text3"]))
            actions_row.addWidget(ac)
        clay.addLayout(actions_row)
        clay.addStretch()

        scroll.setWidget(content)
        main_lay.addWidget(scroll)

    def setup(self, username, db_name):
        self._username = username
        self._db_name  = db_name
        self._welcome.setText(f"Good morning, {username} 👋")
        self._avatar.setText((username or "U")[0].upper())
        self._user_lbl.setText(username)
        self._db_badge.setText(db_name.replace(".db", ""))

# ─────────────────────────────────────────────────────────────
#  SPLIT LAYOUT WRAPPER
# ─────────────────────────────────────────────────────────────
class SplitLayout(QWidget):
    """Left = stacked auth forms | Right = company panel"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: {C['bg_mid']};")
        self._hlay = QHBoxLayout(self)
        self._hlay.setContentsMargins(0, 0, 0, 0)
        self._hlay.setSpacing(0)

        self.stack = QStackedWidget()
        self.stack.setMinimumWidth(380)
        self._hlay.addWidget(self.stack, 1)

        self.panel = CompanyPanel()
        self._hlay.addWidget(self.panel, 1)

# ─────────────────────────────────────────────────────────────
#  MAIN WINDOW
# ─────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    # View indices in QStackedWidget
    IDX_ASKDB    = 0
    IDX_STARTUP  = 1
    IDX_SETTINGS = 2
    IDX_SIGNUP   = 3
    IDX_QR       = 4
    IDX_LOGIN    = 5
    IDX_OTP      = 6

    def __init__(self):
        super().__init__()
        self.setWindowTitle("EvoAura")
        self.resize(1100, 700)
        self.setMinimumSize(880, 580)
        self.setStyleSheet(STYLESHEET)

        self._db_name     = ""
        self._pending_user = ""

        # Central container holds either split or dashboard
        self._central = QWidget()
        self.setCentralWidget(self._central)
        self._root_lay = QVBoxLayout(self._central)
        self._root_lay.setContentsMargins(0, 0, 0, 0)
        self._root_lay.setSpacing(0)

        # ── Build split layout ──────────────────────────────────
        self._split = SplitLayout()
        stack = self._split.stack

        self._v_askdb    = AskDBView();          stack.addWidget(self._v_askdb)    # 0
        self._v_startup  = StartupAuthView();    stack.addWidget(self._v_startup)  # 1
        self._v_settings = CompanySettingsView();stack.addWidget(self._v_settings) # 2
        self._v_signup   = SignupView();         stack.addWidget(self._v_signup)   # 3
        self._v_qr       = QRDisplayView();      stack.addWidget(self._v_qr)       # 4
        self._v_login    = LoginView();          stack.addWidget(self._v_login)    # 5
        self._v_otp      = OTPView();            stack.addWidget(self._v_otp)      # 6

        # Dashboard (full-width, added to root, not split)
        self._v_dash     = DashboardView()

        self._root_lay.addWidget(self._split)

        # ── Wire signals ────────────────────────────────────────
        self._v_askdb.on_next.connect(self._goto_startup)

        self._v_startup.on_success.connect(lambda: self._goto(self.IDX_SETTINGS))
        self._v_startup.show_toast.connect(self._toast)

        self._v_settings.on_save.connect(self._after_settings_save)
        self._v_settings.show_toast.connect(self._toast)

        self._v_signup.on_success.connect(self._after_signup)
        self._v_signup.on_switch_login.connect(lambda: self._goto(self.IDX_LOGIN))
        self._v_signup.show_toast.connect(self._toast)

        self._v_qr.on_done.connect(lambda: self._goto(self.IDX_LOGIN))

        self._v_login.on_success.connect(self._after_login)
        self._v_login.on_switch_signup.connect(lambda: self._goto(self.IDX_SIGNUP))
        self._v_login.show_toast.connect(self._toast)

        self._v_otp.on_success.connect(self._open_dashboard)
        self._v_otp.show_toast.connect(self._toast)

        self._v_dash.on_logout.connect(self._logout)

        # Start on AskDB
        stack.setCurrentIndex(self.IDX_ASKDB)

    # ── Navigation helpers ──────────────────────────────────────
    def _goto(self, idx):
        self._split.stack.setCurrentIndex(idx)

    def _goto_startup(self, db_name):
        self._db_name = db_name
        self._v_startup.set_db_name(db_name)
        self._goto(self.IDX_STARTUP)

    def _after_settings_save(self):
        self._v_signup.set_db_name(self._db_name)
        self._goto(self.IDX_SIGNUP)

    def _after_signup(self, username):
        self._pending_user = username
        secret = "JBSWY3DPEHPK3PXP"
        codes  = ["ABC12345", "DEF67890", "GHI11223", "JKL44556", "MNO77889"]
        self._v_qr.setup(username, secret, codes)
        self._goto(self.IDX_QR)

    def _after_login(self, username):
        self._pending_user = username
        self._v_otp.set_username(username)
        self._goto(self.IDX_OTP)

    def _open_dashboard(self):
        # Swap split for full-width dashboard
        self._split.setParent(None)
        if self._v_dash.parent() is None:
            self._root_lay.addWidget(self._v_dash)
        self._v_dash.setup(self._pending_user, self._db_name)
        self._v_dash.show()

    def _logout(self):
        # Swap back to split layout on login view
        self._v_dash.setParent(None)
        self._root_lay.addWidget(self._split)
        self._split.show()
        self._v_login.set_db_name(self._db_name)
        self._v_login.set_users(["admin", "testuser"])
        self._goto(self.IDX_LOGIN)

    # ── Toast ───────────────────────────────────────────────────
    def _toast(self, message, kind="info"):
        t = Toast(message, kind, self)
        t.raise_()
        t.show()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        # Reposition any visible toasts
        for child in self.findChildren(Toast):
            child.move(self.width() - 340, 20)


# ─────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,       QColor(C["bg_dark"]))
    palette.setColor(QPalette.ColorRole.WindowText,   QColor(C["text"]))
    palette.setColor(QPalette.ColorRole.Base,         QColor(C["input_bg"]))
    palette.setColor(QPalette.ColorRole.AlternateBase,QColor(C["bg_mid"]))
    palette.setColor(QPalette.ColorRole.Text,         QColor(C["text"]))
    palette.setColor(QPalette.ColorRole.Button,       QColor(C["bg_mid"]))
    palette.setColor(QPalette.ColorRole.ButtonText,   QColor(C["text"]))
    palette.setColor(QPalette.ColorRole.Highlight,    QColor(C["accent"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(palette)

    win = MainWindow()
    win.show()
    sys.exit(app.exec())