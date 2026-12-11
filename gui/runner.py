"""Ponte entre a GUI e o solver (sem Qt, para poder ser testada sem janela).

    inputs = default_inputs()          # valores de config/mission.py
    run = run_simulation(inputs)       # corre a subida e calcula as métricas
    data = to_gui_data(run)            # dicionário que a MainWindow.load_results espera
"""

from dataclasses import dataclass, replace

import numpy as np

from analysis.metrics import compute_metrics, format_summary
from analysis.validation import compare_events, format_comparison
from config.mission import STARLINK_MISSION
from models.vehicle import MassBudget, create_falcon9_first_stage
from physics.gravity import STANDARD_GRAVITY
from physics.nozzle import NozzleDesign
from simulation.integrator import simulate


@dataclass(frozen=True)
class SimulationInputs:
    """Parâmetros que o utilizador pode alterar na GUI (todos em SI, ângulos em graus)."""

    initial_mass: float            # kg: massa à descolagem
    propellant_burned: float       # kg: propelente queimado até ao MECO
    kick_angle_deg: float
    vertical_time: float           # s
    g_limit: float                 # g (0 = sem limite)
    cd_factor: float               # fator sobre a tabela Cd(Mach)


@dataclass(frozen=True)
class SimulationRun:
    inputs: SimulationInputs
    vehicle: object
    mission: object
    result: object
    metrics: object


def default_inputs():
    mission = STARLINK_MISSION
    program = mission.program

    return SimulationInputs(
        initial_mass=mission.masses.initial_mass,
        propellant_burned=mission.masses.propellant_mass,
        kick_angle_deg=program.kick_angle_deg,
        vertical_time=program.vertical_time,
        g_limit=0.0 if program.g_limit is None else program.g_limit,
        cd_factor=1.0
    )


def default_nozzle():
    """Tubeira do Merlin 1D fechada com os dados do Engine (ver physics/nozzle.py)."""
    return NozzleDesign.from_engine(create_falcon9_first_stage().engine)


def run_simulation(inputs):
    """Corre a subida com os inputs dados. Levanta ValueError se os inputs forem inválidos."""
    mission = STARLINK_MISSION
    vehicle = create_falcon9_first_stage()

    if inputs.cd_factor <= 0:
        raise ValueError("Cd factor must be positive.")

    vehicle = replace(vehicle, cd_table=tuple(cd * inputs.cd_factor for cd in vehicle.cd_table))
    masses = MassBudget(initial_mass=inputs.initial_mass, propellant_mass=inputs.propellant_burned)
    program = replace(
        mission.program,
        kick_angle_deg=inputs.kick_angle_deg,
        vertical_time=inputs.vertical_time,
        g_limit=inputs.g_limit if inputs.g_limit > 0 else None
    )

    result = simulate(vehicle, masses, program, max_time=mission.max_time)

    return SimulationRun(inputs, vehicle, mission, result, compute_metrics(result, vehicle))


def to_gui_data(run):
    """Converte o resultado no dicionário de listas que a GUI usa (e exporta para CSV).

    As chaves com listas do mesmo comprimento que 'time_s' vão para o CSV exportado.
    """
    r = run.result
    m = run.metrics

    # Trajetória normalizada a [0, 1] para o desenho esquemático (eixos normalizados em separado)
    x_max = max(float(r.x.max()), 1.0)
    y_max = max(float(r.y.max()), 1.0)
    trajectory_xy = [(float(x) / x_max, float(y) / y_max) for x, y in zip(r.x, r.y)]

    nozzle = NozzleDesign.from_engine(run.vehicle.engine)
    chamber_pressure = nozzle.nominal_chamber_pressure * r.throttle

    events = {"Liftoff": 0.0, "Max Q": m.max_q.time, "MECO": m.meco.time}
    event_points = {
        "Max Q": (m.max_q.downrange / x_max, m.max_q.altitude / y_max),
        "MECO": (m.meco.downrange / x_max, m.meco.altitude / y_max),
    }

    return {
        "time_s": r.t.tolist(),
        "altitude_m": r.y.tolist(),
        "downrange_m": r.x.tolist(),
        "velocity_m_s": r.speed.tolist(),
        "mach": r.mach.tolist(),
        "acceleration_m_s2": (r.g_load * STANDARD_GRAVITY).tolist(),     # aceleração própria (tração + aerodinâmica)
        "g_load": r.g_load.tolist(),
        "mass_kg": r.mass.tolist(),
        "thrust_N": r.thrust.tolist(),
        "throttle": r.throttle.tolist(),
        "drag_N": r.drag.tolist(),
        "dynamic_pressure_Pa": r.dynamic_pressure.tolist(),
        "flight_path_angle_deg": np.degrees(r.flight_path_angle).tolist(),
        "ambient_pressure_Pa": r.pressure.tolist(),
        "engines_active": r.engines_active.tolist(),
        "chamber_pressure_Pa": chamber_pressure.tolist(),                          # por motor
        "exit_pressure_Pa": (chamber_pressure * nozzle.exit_pressure_ratio).tolist(),
        # Não vão para o CSV (não são listas de números):
        "trajectory_xy": trajectory_xy,
        "events": events,
        "event_points": event_points,
        "stop_reason": r.stop_reason,
        "delta_v": m.delta_v,
        "summary_text": format_summary(m) + "\n\n" + format_comparison(compare_events(m, run.mission.reference)),
    }
