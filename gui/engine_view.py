"""Separador "Engine": corte de secção de um Merlin 1D colorido por T, p, ρ, Mach ou velocidade.

O desenho é axissimétrico (meia secção espelhada) e o escoamento vem de physics/nozzle.py
(quasi-1D, isentrópico). Atualiza-se a cada instante da simulação com o estrangulamento e a pressão
ambiente desse instante. A pluma é um esquema (só indica sub/sobre-expansão), não uma simulação.
"""

from __future__ import annotations

import numpy as np
import matplotlib
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QPolygonF, QBrush, QLinearGradient
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QComboBox, QFrame

# nome -> (chave em NozzleDesign.fields, unidade, escala logarítmica, fator de conversão, rótulo)
FIELDS = {
    "Temperature": ("temperature", "K", False, 1.0, "Static temperature"),
    "Pressure": ("pressure", "bar", True, 1e-5, "Static pressure (log scale)"),
    "Density": ("density", "kg/m³", True, 1.0, "Density (log scale)"),
    "Mach number": ("mach", "", False, 1.0, "Mach number"),
    "Flow velocity": ("velocity", "m/s", False, 1.0, "Flow velocity"),
}

WALL_THICKNESS = 0.035          # m (ilustrativo)
HEAD_THICKNESS = 0.07           # m (ilustrativo: placa do injetor)
PLUME_LENGTH = 0.75             # m (ilustrativo)
PLUME_MAX_FACTOR = 1.7          # alargamento máximo desenhado da pluma
MIN_THROTTLE = 0.4              # só para fixar a escala de cores (igual a AscentProgram.min_throttle)


def _format(value):
    if value == 0:
        return "0"
    if abs(value) >= 100:
        return f"{value:,.0f}".replace(",", " ")
    if abs(value) >= 10:
        return f"{value:.1f}"
    if abs(value) >= 1:
        return f"{value:.2f}"
    return f"{value:.3g}"


SHORT_EXPANSION = {"underexpanded": "UNDER", "overexpanded": "OVER", "matched": "MATCHED"}


class EngineSection(QWidget):
    def __init__(self, design):
        super().__init__()
        self.design = design
        self.setMinimumSize(560, 520)
        self.field_name = "Temperature"
        self.throttle = 1.0
        self.ambient = 101325.0
        self.caption = "Design point · sea level · 100 % throttle"
        self._lut = [QColor(int(255 * r), int(255 * g), int(255 * b)) for r, g, b, _ in matplotlib.colormaps["inferno"](np.linspace(0, 1, 256))]
        self._ranges = {}

        for name, (key, _, log, _, _) in FIELDS.items():
            low = float(np.min(design.fields(MIN_THROTTLE if log else 1.0)[key]))
            high = float(np.max(design.fields(1.0)[key]))
            self._ranges[name] = (low, high)

    # ------------------------------------------
    def set_operating_point(self, throttle, ambient_pressure, caption):
        self.throttle, self.ambient, self.caption = throttle, ambient_pressure, caption
        self.update()

    def set_field(self, name):
        self.field_name = name
        self.update()

    def _color(self, value, name):
        low, high = self._ranges[name]
        log = FIELDS[name][2]
        value = max(value, low) if log else value
        fraction = (np.log(value) - np.log(low)) / (np.log(high) - np.log(low)) if log else (value - low) / (high - low)
        return self._lut[int(np.clip(fraction, 0.0, 1.0) * 255)]

    # ------------------------------------------
    def paintEvent(self, event):
        d, g = self.design, self.design.geometry
        key, unit, log, conv, title = FIELDS[self.field_name]
        raw = d.fields(self.throttle)[key]          # SI: usado nas cores (a escala está em SI)
        field = raw * conv                          # unidades de apresentação: só para os rótulos
        state = d.state(self.throttle, self.ambient)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#F4F8FC"))

        left, right, top, bottom = 150, 110, 58, 46
        x0, xe, re = g.x[0], g.x[-1], g.r[-1]
        total_length = (xe - x0) + HEAD_THICKNESS + PLUME_LENGTH
        half_width = re * PLUME_MAX_FACTOR + WALL_THICKNESS
        k = min((h - top - bottom) / total_length, (w - left - right) / (2 * half_width))      # px por metro
        cx = left + (w - left - right) / 2

        def px(r):
            return cx + r * k

        def py(x):
            return top + (x - x0 + HEAD_THICKNESS) * k

        # ---- Pluma (esquema) ----
        ratio = state.pressure_ratio
        if not np.isfinite(ratio):
            factor = PLUME_MAX_FACTOR                                              # vácuo
        elif ratio >= 1.0:
            factor = 1.0 + (PLUME_MAX_FACTOR - 1.0) * float(np.tanh(np.log(ratio) / 3.0))     # sub-expandido: alarga
        else:
            factor = 1.0 + 0.35 * float(np.tanh(np.log(ratio) / 1.5))                         # sobre-expandido: estreita
        t = np.linspace(0.0, 1.0, 24)
        plume_r = re * (1.0 + (factor - 1.0) * t**0.6)
        plume = [QPointF(px(-r), py(xe + t_i * PLUME_LENGTH)) for r, t_i in zip(plume_r, t)]
        plume += [QPointF(px(r), py(xe + t_i * PLUME_LENGTH)) for r, t_i in zip(plume_r[::-1], t[::-1])]
        gradient = QLinearGradient(0, py(xe), 0, py(xe + PLUME_LENGTH))
        gradient.setColorAt(0.0, QColor(232, 140, 60, 210))
        gradient.setColorAt(1.0, QColor(232, 140, 60, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(gradient))
        p.drawPolygon(QPolygonF(plume))

        # ---- Interior colorido pelo campo ----
        for i in range(len(g.x) - 1):
            color = self._color(0.5 * (raw[i] + raw[i + 1]), self.field_name)
            quad = QPolygonF([QPointF(px(-g.r[i]), py(g.x[i])), QPointF(px(g.r[i]), py(g.x[i])),
                              QPointF(px(g.r[i + 1]), py(g.x[i + 1])), QPointF(px(-g.r[i + 1]), py(g.x[i + 1]))])
            p.setBrush(color)
            p.setPen(QPen(color, 1))
            p.drawPolygon(quad)

        # ---- Paredes (corte: material a tracejado) ----
        for side in (-1, 1):
            outer = [QPointF(px(side * (r + WALL_THICKNESS)), py(x)) for x, r in zip(g.x, g.r)]
            inner = [QPointF(px(side * r), py(x)) for x, r in zip(g.x, g.r)][::-1]
            wall = QPolygonF(outer + inner)
            p.setPen(QPen(QColor("#2F3F4F"), 1.2))
            p.setBrush(QColor("#7C8D9D"))
            p.drawPolygon(wall)
            p.setBrush(QBrush(QColor("#C9D4DE"), Qt.BrushStyle.BDiagPattern))
            p.drawPolygon(wall)

        # ---- Cabeça do injetor ----
        rc = g.r[0] + WALL_THICKNESS
        p.setPen(QPen(QColor("#2F3F4F"), 1.2))
        p.setBrush(QColor("#43596B"))
        p.drawRect(int(px(-rc)), int(py(x0 - HEAD_THICKNESS)), int(2 * rc * k), int(HEAD_THICKNESS * k))
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor("#FFFFFF"))
        p.drawText(int(px(-rc)), int(py(x0 - HEAD_THICKNESS)), int(2 * rc * k), int(HEAD_THICKNESS * k), Qt.AlignmentFlag.AlignCenter, "INJECTOR")

        # ---- Estações ----
        throat = g.throat_index
        stations = (("CHAMBER", 2, x0 + 0.5 * (g.x[5] - g.x[0])), ("THROAT", throat, 0.0), ("EXIT", len(g.x) - 1, xe))
        p.setFont(QFont("Segoe UI", 9))

        for name, index, xs in stations:
            y = py(xs)
            p.setPen(QPen(QColor("#8197A9"), 1, Qt.PenStyle.DashLine))
            p.drawLine(int(left - 14), int(y), int(px(-g.r[index] - WALL_THICKNESS) - 4), int(y))
            p.setPen(QColor("#43596B"))
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
            p.drawText(14, int(y) - 4, name)
            p.setFont(QFont("Segoe UI", 10))
            p.setPen(QColor("#1C344A"))
            p.drawText(14, int(y) + 14, f"{_format(field[index])} {unit}".strip())

        # ---- Barra de cores ----
        bar_x, bar_w = w - right + 30, 16
        bar_top, bar_bottom = top, h - bottom
        for i in range(bar_bottom - bar_top):
            fraction = 1.0 - i / max(bar_bottom - bar_top - 1, 1)
            p.fillRect(bar_x, bar_top + i, bar_w, 1, self._lut[int(fraction * 255)])
        low, high = self._ranges[self.field_name]
        p.setPen(QColor("#43596B"))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(bar_x - 6, bar_top - 6, f"{_format(high * conv)} {unit}".strip())
        p.drawText(bar_x - 6, bar_bottom + 14, f"{_format(low * conv)} {unit}".strip())

        # ---- Título, legenda e estado da pluma ----
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#60778A"))
        p.drawText(14, 22, f"AXISYMMETRIC SECTION · {title.upper()}")
        p.setPen(QColor("#1C344A"))
        p.drawText(14, 40, self.caption)

        label = {"underexpanded": "UNDEREXPANDED", "overexpanded": "OVEREXPANDED", "matched": "MATCHED"}[state.expansion]
        ratio_text = "pe/pa = ∞" if not np.isfinite(ratio) else f"pe/pa = {ratio:.2f}"
        y_label = int(py(xe)) + 46
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        p.setPen(QColor("#B25E10"))
        p.drawText(14, y_label, label)
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(14, y_label + 16, ratio_text)

        if state.separation_risk:
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
            p.setPen(QColor("#B23A3A"))
            p.drawText(14, y_label + 36, "FLOW SEPARATION RISK")
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(14, y_label + 50, "(pe/pa < 0.4, Summerfield)")

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor("#7A8EA1"))
        p.drawText(14, h - 14, f"Quasi-1D isentropic flow · γ = {d.gas.gamma} · ε = {d.expansion_ratio:g} · plume is schematic")


class Stat(QFrame):
    def __init__(self, title, unit):
        super().__init__()
        self.setObjectName("metric")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(1)
        cap = QLabel(title.upper())
        cap.setObjectName("cap")
        self.value = QLabel("—")
        self.value.setStyleSheet("font-size:15pt;font-weight:650;color:#1C344A")
        self.unit = QLabel(unit)
        self.unit.setObjectName("unit")
        lay.addWidget(cap)
        lay.addWidget(self.value)
        lay.addWidget(self.unit)

    def set_value(self, text):
        self.value.setText(text)


class EngineView(QWidget):
    """Conteúdo do separador Engine: corte do motor + valores do estado de operação."""

    def __init__(self, design):
        super().__init__()
        self.design = design
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("ENGINE CROSS-SECTION · MERLIN 1D (ONE OF THE NINE)"))
        bar.addStretch()
        bar.addWidget(QLabel("COLOR BY"))
        self.combo = QComboBox()
        self.combo.addItems(list(FIELDS))
        self.combo.currentTextChanged.connect(lambda name: self.section.set_field(name))
        bar.addWidget(self.combo)
        root.addLayout(bar)

        body = QHBoxLayout()
        body.setSpacing(12)
        self.section = EngineSection(design)
        frame = QFrame()
        frame.setObjectName("panel")
        QVBoxLayout(frame).addWidget(self.section)
        body.addWidget(frame, 3)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.stats = {}
        specs = [("Chamber pressure", "MPa"), ("Chamber temperature", "K"), ("Throat pressure", "MPa"), ("Exit pressure", "kPa"),
                 ("Ambient pressure", "kPa"), ("Exit Mach", "—"), ("Exit velocity", "m/s"), ("Throttle", "%"),
                 ("Thrust / engine", "kN"), ("Mass flow / engine", "kg/s"), ("Effective Isp", "s"), ("Expansion", "pe / pa")]
        for i, (name, unit) in enumerate(specs):
            card = Stat(name, unit)
            grid.addWidget(card, i // 2, i % 2)
            self.stats[name] = card
        side = QVBoxLayout()
        side.addLayout(grid)
        side.addStretch()
        body.addLayout(side, 2)
        root.addLayout(body, 1)
        self.set_idle()

    def _show(self, throttle, ambient_pressure, caption):
        s = self.design.state(throttle, ambient_pressure)
        self.section.set_operating_point(throttle, ambient_pressure, caption)
        isp = s.thrust / (s.mass_flow * 9.80665) if s.mass_flow > 0 else 0.0
        ratio = "∞" if not np.isfinite(s.pressure_ratio) else f"{s.pressure_ratio:.2f}"
        values = {"Chamber pressure": f"{s.chamber_pressure / 1e6:.2f}", "Chamber temperature": f"{s.chamber_temperature:.0f}",
                  "Throat pressure": f"{s.throat_pressure / 1e6:.2f}", "Exit pressure": f"{s.exit_pressure / 1e3:.1f}",
                  "Ambient pressure": f"{s.ambient_pressure / 1e3:.2f}", "Exit Mach": f"{s.exit_mach:.2f}",
                  "Exit velocity": f"{s.exit_velocity:.0f}", "Throttle": f"{s.throttle * 100:.0f}",
                  "Thrust / engine": f"{s.thrust / 1e3:.0f}", "Mass flow / engine": f"{s.mass_flow:.0f}",
                  "Effective Isp": f"{isp:.0f}", "Expansion": f"{SHORT_EXPANSION[s.expansion]} {ratio}"}
        for name, text in values.items():
            self.stats[name].set_value(text)

    def set_idle(self):
        """Antes de correr a simulação: ponto de projeto (nível do mar, plena tração)."""
        self._show(1.0, 101325.0, "Design point · sea level · 100 % throttle")

    def update_frame(self, throttle, ambient_pressure, time_s, altitude_m):
        self._show(throttle, ambient_pressure, f"t = {time_s:.1f} s · altitude {altitude_m / 1000:.1f} km · throttle {throttle * 100:.0f} %")
