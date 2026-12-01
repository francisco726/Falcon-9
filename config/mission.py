"""Configuração da missão: massas (INPUT), programa de voo e dados reais para comparar.

Tudo o que é hipótese ou valor por confirmar está marcado com ASSUMPTION ou TODO.
"""

from dataclasses import dataclass, field

from data import falcon9 as f9
from models.vehicle import MassBudget
from simulation.ascent import AscentProgram


@dataclass(frozen=True)
class RealFlightReference:
    """Valores reais (transmissão / press kit) a comparar com a simulação. None = por preencher.

    Unidades SI: s, m, m/s. Preencher com os valores da missão escolhida.
    """

    max_q_time: float = None                    # s
    max_q_altitude: float = None                # m
    max_q_speed: float = None                   # m/s
    meco_time: float = None                     # s
    meco_altitude: float = None                 # m
    meco_speed: float = None                    # m/s
    meco_downrange: float = None                # m (se disponível)
    max_g: float = None                         # g (se disponível)


@dataclass(frozen=True)
class MissionConfig:
    name: str
    masses: MassBudget                          # INPUT: massa à descolagem e propelente queimado até ao MECO
    program: AscentProgram
    max_time: float = 400.0                     # s (limite de segurança da integração)
    reference: RealFlightReference = field(default_factory=RealFlightReference)


# ==========================================
# MISSÃO STARLINK (aterragem em drone ship)
# ==========================================

# ASSUMPTION: massa à descolagem do falcon9.py. Substituir pela massa da missão escolhida
# (1.º andar + 2.º andar + carenagem + carga Starlink).
LIFTOFF_MASS = f9.initial_mass                                     # kg

# ASSUMPTION: o booster guarda propelente para a aterragem, por isso não queima tudo.
# Reserva estimada (sem fonte): ajustar para o tempo de MECO da missão.
PROPELLANT_RESERVE = 5000.0                                        # kg
PROPELLANT_BURNED = f9.propellant_mass_first_stage - PROPELLANT_RESERVE


STARLINK_PROGRAM = AscentProgram(
    # ASSUMPTION: valores de arranque. Calibrar com a telemetria (ver validation.py).
    # O gravity turn é MUITO sensível ao kick: 1 a 2 graus mudam o MECO de 90 km para 55 km, e a partir
    # de ~3 graus o veículo cai (ver o varrimento em main.py). 1.5 dá um MECO numa gama típica.
    vertical_time=8.0,
    kick_angle_deg=1.5,
    kick_duration=5.0,
    blend_time=8.0,
    # ASSUMPTION: estrangulamento perto do Max Q (tempos e fração por calibrar com a transmissão).
    throttle_times=(0.0, 55.0, 65.0, 85.0, 95.0),
    throttle_values=(1.0, 1.0, 0.7, 0.7, 1.0),
    # ASSUMPTION: limite de aceleração no fim da queima (parâmetro livre; testar com e sem limite).
    g_limit=4.0,
    min_throttle=0.4,
)


STARLINK_MISSION = MissionConfig(
    name="Falcon 9 Block 5 - Starlink (drone ship)",
    masses=MassBudget(initial_mass=LIFTOFF_MASS, propellant_mass=PROPELLANT_BURNED),
    program=STARLINK_PROGRAM,
    reference=RealFlightReference(),            # TODO: preencher com os valores da missão escolhida
)
