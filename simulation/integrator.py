"""Integração da subida: liga atmosfera, gravidade, aerodinâmica, motor e guiagem ao solve_ivp.

Há UMA só função que calcula as condições de voo (flight_conditions). É usada pela derivada
(durante a integração) e na reconstrução das grandezas (depois), para não haver duas versões da física.
"""

from dataclasses import dataclass
from math import atan2, cos, hypot, sin, pi

import numpy as np
from scipy.integrate import solve_ivp

from models.state import State, derivative_to_array
from models.vehicle import MassBudget
from physics.aerodynamics import calculate_aerodynamic_forces
from physics.atmosphere import get_atmosphere
from physics.dynamics import calculate_state_derivative
from physics.gravity import STANDARD_GRAVITY, get_gravitic_acceleration
from simulation.events import make_ground_event, make_meco_event


# ==========================================
# CONDIÇÕES DE VOO NUM INSTANTE
# ==========================================

@dataclass(frozen=True)
class FlightPoint:
    throttle: float
    engines_active: int
    thrust: float                  # N
    mass_flow_rate: float          # kg/s
    thrust_angle: float            # rad, com a horizontal
    gravity: float                 # m/s^2
    density: float                 # kg/m^3
    pressure: float                # Pa
    mach: float
    drag_coefficient: float
    forces: object                 # AerodynamicForces


def flight_conditions(t, state, vehicle, program):
    _, pressure, density, sound_speed = get_atmosphere(state.y)

    mach = state.speed / sound_speed
    drag_coefficient = vehicle.drag_coefficient(mach)

    forces = calculate_aerodynamic_forces(
        density, state.vx, state.vy,
        drag_coefficient, vehicle.lift_coefficient, vehicle.reference_area
    )

    engines_active = program.engines_active(t, vehicle.engine.number_of_engines)
    throttle = program.throttle(t, vehicle.engine, pressure, state.mass, engines_active)
    output = vehicle.engine.operating_point(pressure, throttle, engines_active)

    return FlightPoint(
        throttle=throttle,
        engines_active=engines_active,
        thrust=output.thrust,
        mass_flow_rate=output.mass_flow_rate,
        thrust_angle=program.thrust_angle(t, state.vx, state.vy),
        gravity=get_gravitic_acceleration(state.y),
        density=density,
        pressure=pressure,
        mach=mach,
        drag_coefficient=drag_coefficient,
        forces=forces
    )


def make_rhs(vehicle, program):
    def rhs(t, y):
        state = State.from_array(y)
        point = flight_conditions(t, state, vehicle, program)

        derivative = calculate_state_derivative(
            state, point.thrust, point.thrust_angle,
            point.gravity, point.forces, point.mass_flow_rate
        )

        return derivative_to_array(derivative)

    return rhs


# ==========================================
# RESULTADO
# ==========================================

@dataclass(frozen=True)
class AscentResult:
    """Histórico da subida, amostrado a passo fixo. Unidades SI, ângulos em rad."""

    stop_reason: str               # "meco", "ground" ou "max_time"
    burnout_mass: float

    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    vx: np.ndarray
    vy: np.ndarray
    mass: np.ndarray

    speed: np.ndarray
    flight_path_angle: np.ndarray
    thrust_angle: np.ndarray
    mach: np.ndarray
    density: np.ndarray
    pressure: np.ndarray
    dynamic_pressure: np.ndarray
    drag_coefficient: np.ndarray
    drag: np.ndarray               # N (módulo)
    thrust: np.ndarray
    throttle: np.ndarray
    engines_active: np.ndarray
    mass_flow_rate: np.ndarray
    gravity: np.ndarray
    g_load: np.ndarray             # aceleração própria (tração + aerodinâmica) / g0


def simulate(vehicle, masses, program, max_time=400.0, output_step=0.05,
             rtol=1e-8, atol=1e-6, max_step=0.5):
    """Integra a subida desde o repouso até ao MECO (massa = masses.burnout_mass).

    vehicle : models.vehicle.Vehicle
    masses  : models.vehicle.MassBudget   (INPUT: massa inicial e propelente queimado)
    program : simulation.ascent.AscentProgram
    """
    if not isinstance(masses, MassBudget):
        raise TypeError("masses must be a MassBudget.")

    initial_state = State.at_rest(masses.initial_mass)

    meco = make_meco_event(masses.burnout_mass)
    ground = make_ground_event()

    solution = solve_ivp(
        make_rhs(vehicle, program),
        (0.0, max_time),
        initial_state.to_array(),
        method="RK45",
        events=[meco, ground],
        dense_output=True,
        rtol=rtol, atol=atol, max_step=max_step
    )

    if not solution.success:
        raise RuntimeError(f"Integration failed: {solution.message}")

    if solution.t_events[0].size:
        stop_reason = "meco"
    elif solution.t_events[1].size:
        stop_reason = "ground"
    else:
        stop_reason = "max_time"

    end_time = float(solution.t[-1])
    t = np.append(np.arange(0.0, end_time, output_step), end_time)

    return _reconstruct(solution.sol(t), t, vehicle, program, stop_reason, masses.burnout_mass)


def _reconstruct(states, t, vehicle, program, stop_reason, burnout_mass):
    n = t.size
    names = (
        "speed", "flight_path_angle", "thrust_angle", "mach", "density", "pressure",
        "dynamic_pressure", "drag_coefficient", "drag", "thrust", "throttle",
        "engines_active", "mass_flow_rate", "gravity", "g_load"
    )
    values = {name: np.zeros(n) for name in names}

    for i in range(n):
        state = State.from_array(states[:, i])
        point = flight_conditions(t[i], state, vehicle, program)
        forces = point.forces

        speed = state.speed
        values["speed"][i] = speed
        # Com velocidade ~0 a direção da velocidade não existe: assume-se igual à da tração
        values["flight_path_angle"][i] = atan2(state.vy, state.vx) if speed > 0.5 else point.thrust_angle
        values["thrust_angle"][i] = point.thrust_angle
        values["mach"][i] = point.mach
        values["density"][i] = point.density
        values["pressure"][i] = point.pressure
        values["dynamic_pressure"][i] = forces.dynamic_pressure
        values["drag_coefficient"][i] = point.drag_coefficient
        values["drag"][i] = hypot(forces.drag_x, forces.drag_y)
        values["thrust"][i] = point.thrust
        values["throttle"][i] = point.throttle
        values["engines_active"][i] = point.engines_active
        values["mass_flow_rate"][i] = point.mass_flow_rate
        values["gravity"][i] = point.gravity

        force_x = point.thrust * cos(point.thrust_angle) + forces.total_x
        force_y = point.thrust * sin(point.thrust_angle) + forces.total_y
        values["g_load"][i] = hypot(force_x, force_y) / (state.mass * STANDARD_GRAVITY)

    return AscentResult(
        stop_reason=stop_reason,
        burnout_mass=burnout_mass,
        t=t, x=states[0], y=states[1], vx=states[2], vy=states[3], mass=states[4],
        **values
    )
