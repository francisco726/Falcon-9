
from dataclasses import dataclass
from math import cos, sin, isfinite

from physics.aerodynamics import AerodynamicForces


@dataclass(frozen=True)
class StateDerivative:
    x: float
    y: float
    vx: float
    vy: float
    mass: float


# State derivatives (derivadas do estado) representam a taxa de variação das variáveis que descrevem o estado do foguete ao longo do tempo
def calculate_state_derivative(                       
    state,
    thrust,
    thrust_angle,                    # ângulo com a horizontal
    gravity,
    aerodynamic_forces,
    mass_flow_rate
):
    values = (thrust, thrust_angle, gravity, mass_flow_rate)


    # Debug
    if not all(isfinite(value) for value in values):
        raise ValueError("All inputs must be finite.")

    if state.mass <= 0:
        raise ValueError("Vehicle mass must be positive.")

    if thrust < 0 or gravity < 0 or mass_flow_rate < 0:
        raise ValueError("Thrust, gravity and mass flow rate must be non-negative.")


    thrust_x = thrust * cos(thrust_angle)
    thrust_y = thrust * sin(thrust_angle)

    weight = state.mass * gravity

    force_x = thrust_x + aerodynamic_forces.total_x
    force_y = thrust_y + aerodynamic_forces.total_y - weight

    acceleration_x = force_x / state.mass
    acceleration_y = force_y / state.mass

    return StateDerivative(
        x=state.vx,
        y=state.vy,
        vx=acceleration_x,
        vy=acceleration_y,
        mass=-mass_flow_rate
    )
