"""Escoamento quasi-1D dentro da tubeira (gás perfeito, isentrópico, composição congelada).

Serve para o corte de secção do motor na GUI e fecha o modelo de models/engine.py com o que se passa
dentro da tubeira: temperatura, pressão, densidade, Mach e velocidade ao longo do eixo.

O modelo é FECHADO com os dados que o Engine já usa (tração no vácuo, caudal, área de saída):
  - A_e, F_vac e mdot vêm do Engine;
  - são HIPÓTESES (ASSUMPTION): gamma e massa molar do gás de escape e a razão de expansão A_e/A_t;
  - ficam DERIVADOS: A_t, c*, pressão na câmara p_c e temperatura na câmara T_c.

Com estrangulamento, p_c escala com o caudal (c* constante) e T_c mantém-se: os perfis de T, Mach e
velocidade ao longo da tubeira só dependem da geometria e do gás; a pressão e a densidade escalam com p_c.
A pressão ambiente só afeta a saída: o jato fica sub ou sobre-expandido (e, se pe/pa for muito baixo,
há risco de descolamento do escoamento; o critério de Summerfield é uma regra prática, não é modelado na tração).
"""

from dataclasses import dataclass
from math import isfinite, radians, sin, cos, sqrt, tan

import numpy as np
from scipy.optimize import brentq

UNIVERSAL_GAS_CONSTANT = 8.314462618       # J/(mol K)
SUMMERFIELD_RATIO = 0.4                    # pe/pa abaixo disto: risco de descolamento (regra prática)
MATCHED_TOLERANCE = 0.05                   # |pe/pa - 1| abaixo disto: tubeira adaptada


# ==========================================
# RELAÇÕES ISENTRÓPICAS
# ==========================================

def area_ratio(mach, gamma):
    """A/A* em função do Mach (escoamento isentrópico quasi-1D)."""
    return (1.0 / mach) * ((2.0 / (gamma + 1.0)) * (1.0 + 0.5 * (gamma - 1.0) * mach**2)) ** ((gamma + 1.0) / (2.0 * (gamma - 1.0)))


def mach_from_area_ratio(ratio, gamma, supersonic=True):
    """Inverte A/A*: devolve o Mach do ramo supersónico (ou subsónico)."""
    if not (isfinite(ratio) and ratio >= 1.0):
        raise ValueError("Area ratio must be finite and >= 1.")

    if ratio == 1.0:
        return 1.0

    def residual(mach):
        return area_ratio(mach, gamma) - ratio

    return brentq(residual, 1.0 + 1e-12, 60.0) if supersonic else brentq(residual, 1e-9, 1.0 - 1e-12)


def temperature_ratio(mach, gamma):
    """T/T_c."""
    return 1.0 / (1.0 + 0.5 * (gamma - 1.0) * mach**2)


def pressure_ratio(mach, gamma):
    """p/p_c."""
    return temperature_ratio(mach, gamma) ** (gamma / (gamma - 1.0))


def vandenkerckhove(gamma):
    """Função Γ(γ): c* = sqrt(R T_c) / Γ."""
    return sqrt(gamma) * (2.0 / (gamma + 1.0)) ** ((gamma + 1.0) / (2.0 * (gamma - 1.0)))


def thrust_coefficient_vacuum(gamma, expansion_ratio, exit_pressure_ratio):
    """C_F no vácuo: Γ sqrt(2γ/(γ-1) (1-(pe/pc)^((γ-1)/γ))) + ε pe/pc."""
    momentum = vandenkerckhove(gamma) * sqrt(2.0 * gamma / (gamma - 1.0) * (1.0 - exit_pressure_ratio ** ((gamma - 1.0) / gamma)))
    return momentum + expansion_ratio * exit_pressure_ratio


# ==========================================
# GÁS E GEOMETRIA
# ==========================================

@dataclass(frozen=True)
class ExhaustGas:
    """Gás de escape equivalente (ASSUMPTION: valores típicos de LOX/RP-1)."""

    gamma: float = 1.2
    molar_mass: float = 0.022              # kg/mol

    def __post_init__(self):
        if not (isfinite(self.gamma) and self.gamma > 1.0):
            raise ValueError("gamma must be finite and greater than 1.")

        if not (isfinite(self.molar_mass) and self.molar_mass > 0.0):
            raise ValueError("Molar mass must be finite and positive.")

    @property
    def gas_constant(self):
        return UNIVERSAL_GAS_CONSTANT / self.molar_mass          # J/(kg K)


@dataclass(frozen=True)
class NozzleGeometry:
    """Contorno interior da câmara e tubeira (eixo x desde a face do injetor, garganta em x = 0)."""

    x: np.ndarray                          # m
    r: np.ndarray                          # m
    throat_index: int
    throat_radius: float

    @property
    def area_ratio(self):
        return (self.r / self.throat_radius) ** 2


def build_geometry(throat_radius, expansion_ratio, contraction_ratio=3.0, chamber_length_in_throat_radii=3.0,
                   convergent_half_angle_deg=30.0, bell_fraction=0.8, entrance_angle_deg=30.0, exit_angle_deg=8.0):
    """Contorno ILUSTRATIVO: câmara cilíndrica, cone convergente, raios da garganta e sino parabólico (Rao).

    Os parâmetros de forma (razão de contração, ângulos, comprimento) são genéricos: só a garganta e a saída
    vêm dos dados do motor. O sino é uma parábola (Bézier quadrática) entre o fim do arco da garganta e a saída.
    """
    if not (isfinite(throat_radius) and throat_radius > 0.0):
        raise ValueError("Throat radius must be positive.")

    if expansion_ratio <= 1.0:
        raise ValueError("Expansion ratio must be greater than 1.")

    rt = throat_radius
    rc = rt * sqrt(contraction_ratio)
    alpha = radians(convergent_half_angle_deg)
    theta_n = radians(entrance_angle_deg)
    theta_e = radians(exit_angle_deg)

    # Arco a montante da garganta (raio 1.5 rt)
    r_up = 1.5 * rt
    phi_up = np.linspace(alpha, 0.0, 12)
    arc_up_x = -r_up * np.sin(phi_up)
    arc_up_r = rt + r_up * (1.0 - np.cos(phi_up))

    # Cone convergente até à câmara
    x1, r1 = arc_up_x[0], arc_up_r[0]
    if rc <= r1:
        raise ValueError("Contraction ratio too small for this convergent geometry.")
    x2 = x1 - (rc - r1) / tan(alpha)
    cone_x = np.linspace(x2, x1, 14, endpoint=False)
    cone_r = np.linspace(rc, r1, 14, endpoint=False)

    # Câmara cilíndrica
    x3 = x2 - chamber_length_in_throat_radii * rt
    chamber_x = np.linspace(x3, x2, 6, endpoint=False)
    chamber_r = np.full_like(chamber_x, rc)

    # Arco a jusante da garganta (raio 0.382 rt) e sino parabólico
    r_down = 0.382 * rt
    phi_down = np.linspace(0.0, theta_n, 10)
    arc_down_x = r_down * np.sin(phi_down)
    arc_down_r = rt + r_down * (1.0 - np.cos(phi_down))

    xn, rn = arc_down_x[-1], arc_down_r[-1]
    re = rt * sqrt(expansion_ratio)
    xe = bell_fraction * (sqrt(expansion_ratio) - 1.0) * rt / tan(radians(15.0))
    xq = (re - rn + tan(theta_n) * xn - tan(theta_e) * xe) / (tan(theta_n) - tan(theta_e))
    rq = rn + tan(theta_n) * (xq - xn)

    s = np.linspace(0.0, 1.0, 120)[1:]
    bell_x = (1 - s) ** 2 * xn + 2 * (1 - s) * s * xq + s**2 * xe
    bell_r = (1 - s) ** 2 * rn + 2 * (1 - s) * s * rq + s**2 * re

    x = np.concatenate([chamber_x, cone_x, arc_up_x, arc_down_x[1:], bell_x])
    r = np.concatenate([chamber_r, cone_r, arc_up_r, arc_down_r[1:], bell_r])
    throat_index = int(np.argmin(np.abs(x)))

    return NozzleGeometry(x=x, r=r, throat_index=throat_index, throat_radius=rt)


# ==========================================
# PROJETO DA TUBEIRA E ESTADO DE OPERAÇÃO
# ==========================================

@dataclass(frozen=True)
class NozzleState:
    """Condições de funcionamento de UM motor para um dado estrangulamento e pressão ambiente."""

    throttle: float
    ambient_pressure: float                # Pa
    chamber_pressure: float                # Pa
    chamber_temperature: float             # K
    throat_pressure: float                 # Pa
    exit_pressure: float                   # Pa
    exit_temperature: float                # K
    exit_mach: float
    exit_velocity: float                   # m/s
    mass_flow: float                       # kg/s
    thrust: float                          # N (igual a Engine.thrust para 1 motor)
    pressure_ratio: float                  # pe / pa (inf no vácuo)
    expansion: str                         # "underexpanded", "matched" ou "overexpanded"
    separation_risk: bool                  # pe/pa < critério de Summerfield


@dataclass(frozen=True)
class NozzleDesign:
    gas: ExhaustGas
    expansion_ratio: float
    throat_area: float                     # m^2
    exit_area: float                       # m^2
    mass_flow_nominal: float               # kg/s (plena tração)
    thrust_vacuum: float                   # N
    c_star: float                          # m/s
    thrust_coefficient_vacuum: float
    nominal_chamber_pressure: float        # Pa (plena tração)
    chamber_temperature: float             # K
    exit_mach: float
    exit_pressure_ratio: float             # pe / pc
    geometry: NozzleGeometry
    mach: np.ndarray                       # ao longo do contorno
    temperature_ratio: np.ndarray          # T / T_c
    pressure_ratio: np.ndarray             # p / p_c

    @classmethod
    def from_engine(cls, engine, gas=None, expansion_ratio=16.0):
        """Fecha o modelo da tubeira com os dados de um models.engine.Engine (ASSUMPTION: gas e expansion_ratio)."""
        gas = gas or ExhaustGas()

        if not (isfinite(expansion_ratio) and expansion_ratio > 1.0):
            raise ValueError("Expansion ratio must be finite and greater than 1.")

        gamma = gas.gamma
        throat_area = engine.exit_area / expansion_ratio
        exit_mach = mach_from_area_ratio(expansion_ratio, gamma, supersonic=True)
        exit_pressure_ratio = pressure_ratio(exit_mach, gamma)

        cf_vacuum = thrust_coefficient_vacuum(gamma, expansion_ratio, exit_pressure_ratio)
        c_star = engine.exhaust_velocity / cf_vacuum                 # c_ef = Isp_vac * g0 = C_F * c*
        chamber_pressure = engine.mass_flow_per_engine * c_star / throat_area
        chamber_temperature = (c_star * vandenkerckhove(gamma)) ** 2 / gas.gas_constant

        geometry = build_geometry(sqrt(throat_area / np.pi), expansion_ratio)
        ratios = geometry.area_ratio
        mach = np.empty_like(ratios)

        for i, ratio in enumerate(ratios):
            mach[i] = mach_from_area_ratio(max(ratio, 1.0), gamma, supersonic=i >= geometry.throat_index)

        return cls(
            gas=gas, expansion_ratio=expansion_ratio, throat_area=throat_area, exit_area=engine.exit_area,
            mass_flow_nominal=engine.mass_flow_per_engine, thrust_vacuum=engine.thrust_vacuum,
            c_star=c_star, thrust_coefficient_vacuum=cf_vacuum,
            nominal_chamber_pressure=chamber_pressure, chamber_temperature=chamber_temperature,
            exit_mach=exit_mach, exit_pressure_ratio=exit_pressure_ratio, geometry=geometry, mach=mach,
            temperature_ratio=temperature_ratio(mach, gamma), pressure_ratio=pressure_ratio(mach, gamma)
        )

    # ------------------------------------------
    # Campos ao longo da tubeira
    # ------------------------------------------
    def fields(self, throttle=1.0):
        """Campos ao longo do contorno para um estrangulamento dado (0..1)."""
        if not (isfinite(throttle) and 0.0 <= throttle <= 1.0):
            raise ValueError("Throttle must be between 0 and 1.")

        pressure = throttle * self.nominal_chamber_pressure * self.pressure_ratio
        temperature = self.chamber_temperature * self.temperature_ratio
        sound_speed = np.sqrt(self.gas.gamma * self.gas.gas_constant * temperature)

        return {
            "pressure": pressure,
            "temperature": temperature,
            "density": pressure / (self.gas.gas_constant * temperature),
            "mach": self.mach,
            "velocity": self.mach * sound_speed,
        }

    # ------------------------------------------
    # Estado de operação
    # ------------------------------------------
    def state(self, throttle, ambient_pressure):
        if not (isfinite(throttle) and 0.0 <= throttle <= 1.0):
            raise ValueError("Throttle must be between 0 and 1.")

        if not (isfinite(ambient_pressure) and ambient_pressure >= 0.0):
            raise ValueError("Ambient pressure must be finite and non-negative.")

        gamma = self.gas.gamma
        chamber_pressure = throttle * self.nominal_chamber_pressure
        exit_pressure = chamber_pressure * self.exit_pressure_ratio
        exit_temperature = self.chamber_temperature * temperature_ratio(self.exit_mach, gamma)
        exit_velocity = self.exit_mach * sqrt(gamma * self.gas.gas_constant * exit_temperature)
        throat_pressure = chamber_pressure * pressure_ratio(1.0, gamma)

        ratio = exit_pressure / ambient_pressure if ambient_pressure > 0.0 else float("inf")

        if abs(ratio - 1.0) <= MATCHED_TOLERANCE:
            expansion = "matched"
        elif ratio > 1.0:
            expansion = "underexpanded"
        else:
            expansion = "overexpanded"

        return NozzleState(
            throttle=throttle, ambient_pressure=ambient_pressure,
            chamber_pressure=chamber_pressure, chamber_temperature=self.chamber_temperature,
            throat_pressure=throat_pressure, exit_pressure=exit_pressure, exit_temperature=exit_temperature,
            exit_mach=self.exit_mach, exit_velocity=exit_velocity,
            mass_flow=throttle * self.mass_flow_nominal,
            thrust=max(0.0, throttle * self.thrust_vacuum - ambient_pressure * self.exit_area),
            pressure_ratio=ratio, expansion=expansion, separation_risk=ratio < SUMMERFIELD_RATIO
        )
