from dataclasses import dataclass
from math import isfinite

import numpy as np

from models.engine import Engine


@dataclass(frozen=True)
class MassBudget:
    """Massas que são INPUT da simulação.

    initial_mass     : massa à descolagem [kg]
    propellant_mass  : propelente queimado até ao MECO [kg]
                       (pode ser menor do que o total do andar, por exemplo se o booster
                        guarda propelente para a aterragem)
    """

    initial_mass: float
    propellant_mass: float

    def __post_init__(self):
        if not (isfinite(self.initial_mass) and isfinite(self.propellant_mass)):
            raise ValueError("Masses must be finite.")

        if self.initial_mass <= 0:
            raise ValueError("Initial mass must be positive.")

        if not 0 <= self.propellant_mass < self.initial_mass:
            raise ValueError("Propellant mass must be non-negative and smaller than the initial mass.")

    @property
    def burnout_mass(self):
        """Massa no MECO [kg]."""
        return self.initial_mass - self.propellant_mass

    @classmethod
    def from_burnout_mass(cls, initial_mass, burnout_mass):
        """Alternativa: dar a massa no MECO em vez do propelente queimado."""
        return cls(initial_mass=initial_mass, propellant_mass=initial_mass - burnout_mass)


@dataclass(frozen=True)
class Vehicle:
    """Propriedades fixas do veículo (a massa NÃO está aqui: é input da simulação, ver MassBudget).

    mach_table / cd_table : tabela Cd(Mach), interpolada linearmente (Mach crescente).
    reference_area        : área a que o Cd está referido [m^2]. Usar sempre a mesma na calibração.
    lift_coefficient      : 0 num gravity turn (tração alinhada com a velocidade).
    """

    name: str
    engine: Engine
    reference_area: float
    mach_table: tuple
    cd_table: tuple
    lift_coefficient: float = 0.0

    def __post_init__(self):
        if not (isfinite(self.reference_area) and self.reference_area > 0):
            raise ValueError("Reference area must be finite and positive.")

        mach = np.asarray(self.mach_table, dtype=np.float64)
        cd = np.asarray(self.cd_table, dtype=np.float64)

        if mach.ndim != 1 or mach.shape != cd.shape or mach.size == 0:
            raise ValueError("Mach and Cd tables must be 1D, non-empty and of the same length.")

        if not (np.all(np.isfinite(mach)) and np.all(np.isfinite(cd))):
            raise ValueError("Mach and Cd tables must be finite.")

        if mach[0] < 0 or np.any(np.diff(mach) <= 0):
            raise ValueError("Mach table must be non-negative and strictly increasing.")

        if np.any(cd < 0):
            raise ValueError("Drag coefficients must be non-negative.")

    def drag_coefficient(self, mach):
        """Cd para o Mach dado (fora da tabela mantém o valor da extremidade)."""
        return float(np.interp(abs(mach), self.mach_table, self.cd_table))

    def thrust_to_weight(self, mass, ambient_pressure, gravity, throttle=1.0):
        """Relação tração/peso para a massa dada."""
        if mass <= 0 or gravity <= 0:
            raise ValueError("Mass and gravity must be positive.")

        return self.engine.thrust(ambient_pressure, throttle) / (mass * gravity)


def create_falcon9_first_stage():
    """Falcon 9 (1.º andar) a partir de data/falcon9.py, com Cd constante até haver tabela Cd(Mach)."""
    from data import falcon9 as f9

    engine = Engine(
        thrust_sea_level=f9.thrust_merlin_1d_sea_level,
        thrust_vacuum=f9.thrust_merlin_1d_vacuum,
        isp_vacuum=f9.isp_merlin_1d_vacuum,
        number_of_engines=f9.number_of_first_stage_engines
    )

    return Vehicle(
        name="Falcon 9 Block 5 - first stage",
        engine=engine,
        reference_area=f9.reference_area,
        mach_table=(0.0, 10.0),
        cd_table=(f9.cd_constant, f9.cd_constant)
    )
