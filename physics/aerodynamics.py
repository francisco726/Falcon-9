from dataclasses import dataclass
from math import hypot, isfinite


@dataclass(frozen=True)
class AerodynamicForces:
    dynamic_pressure: float
    drag_x: float
    drag_y: float
    lift_x: float
    lift_y: float
    total_x: float
    total_y: float


def calculate_dynamic_pressure(density, velocity):
    if not isfinite(density) or density < 0:
        raise ValueError("Density must be finite and non-negative.")

    if not isfinite(velocity):
        raise ValueError("Velocity must be finite.")

    return 0.5 * density * velocity**2


def calculate_aerodynamic_forces(
    density,
    velocity_x,
    velocity_y,
    drag_coefficient,
    lift_coefficient,
    reference_area
):
    values = (
        density, velocity_x, velocity_y,
        drag_coefficient, lift_coefficient, reference_area
    )

    # Debug
    if not all(isfinite(value) for value in values):
        raise ValueError("All inputs must be finite.")

    if density < 0 or drag_coefficient < 0 or reference_area < 0:
        raise ValueError("Density, drag coefficient and reference area must be non-negative.")

    velocity = hypot(velocity_x, velocity_y)
    dynamic_pressure = calculate_dynamic_pressure(density, velocity)

    if velocity == 0:
        return AerodynamicForces(
            dynamic_pressure=0.0,
            drag_x=0.0,
            drag_y=0.0,
            lift_x=0.0,
            lift_y=0.0,
            total_x=0.0,
            total_y=0.0
        )

    drag = dynamic_pressure * drag_coefficient * reference_area
    lift = dynamic_pressure * lift_coefficient * reference_area

    unit_x = velocity_x / velocity
    unit_y = velocity_y / velocity

    drag_x = -drag * unit_x
    drag_y = -drag * unit_y

    lift_x = -lift * unit_y
    lift_y = lift * unit_x

    return AerodynamicForces(
        dynamic_pressure=dynamic_pressure,
        drag_x=drag_x,
        drag_y=drag_y,
        lift_x=lift_x,
        lift_y=lift_y,
        total_x=drag_x + lift_x,
        total_y=drag_y + lift_y
    )
