from dataclasses import dataclass
from math import atan2, hypot, isfinite

import numpy as np


STATE_SIZE = 5


@dataclass(frozen=True)
class State:
    """Estado 2D do foguetão (unidades SI).

    x, y   : posição horizontal e altitude [m]
    vx, vy : componentes da velocidade [m/s]
    mass   : massa instantânea [kg]
    """

    x: float
    y: float
    vx: float
    vy: float
    mass: float

    def __post_init__(self):
        values = (self.x, self.y, self.vx, self.vy, self.mass)

        if not all(isfinite(value) for value in values):
            raise ValueError("State values must be finite.")

        if self.mass <= 0:
            raise ValueError("Vehicle mass must be positive.")

    # ------------------------------------------
    # Grandezas derivadas
    # ------------------------------------------
    @property
    def altitude(self):
        return self.y

    @property
    def speed(self):
        return hypot(self.vx, self.vy)

    @property
    def flight_path_angle(self):
        """Ângulo da velocidade com a horizontal [rad] (90° = subida vertical)."""
        return atan2(self.vy, self.vx)

    # ------------------------------------------
    # Construção e conversão (ponte para o solve_ivp)
    # ------------------------------------------
    @classmethod
    def at_rest(cls, mass, x=0.0, y=0.0):
        """Estado inicial: veículo parado na plataforma, com a massa de descolagem dada."""
        return cls(x=x, y=y, vx=0.0, vy=0.0, mass=mass)

    def to_array(self):
        return np.array([self.x, self.y, self.vx, self.vy, self.mass], dtype=np.float64)

    @classmethod
    def from_array(cls, array):
        values = np.asarray(array, dtype=np.float64)

        if values.shape != (STATE_SIZE,):
            raise ValueError(f"State array must have shape ({STATE_SIZE},), got {values.shape}.")

        return cls(*map(float, values))


def derivative_to_array(derivative):
    """Converte um StateDerivative (physics/dynamics.py) no array que o solve_ivp espera."""
    return np.array(
        [derivative.x, derivative.y, derivative.vx, derivative.vy, derivative.mass],
        dtype=np.float64
    )
