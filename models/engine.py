from dataclasses import dataclass
from math import isfinite

from physics.gravity import STANDARD_GRAVITY


SEA_LEVEL_PRESSURE = 101325.0              # Pa (atmosfera padrão; igual a p0 em atmosphere.py)


@dataclass(frozen=True)
class EngineOutput:
    thrust: float                          # N
    mass_flow_rate: float                  # kg/s


@dataclass(frozen=True)
class Engine:
    """Conjunto de motores iguais de um andar.

    Modelo simplificado:
      - O caudal mássico nominal por motor é fixo: mdot = T_vac / (Isp_vac * g0).
      - A área de saída da tubeira obtém-se da diferença entre a tração no vácuo e ao nível do mar:
            A_e = (T_vac - T_sl) / p_ref
      - Com estrangulamento 'throttle' (0 a 1), o caudal e a tração no vácuo escalam com ele
        e a tração varia com a pressão ambiente:
            T = throttle * T_vac - p * A_e
      - Não modela descolamento do jato dentro da tubeira.
    """

    thrust_sea_level: float                # N por motor
    thrust_vacuum: float                   # N por motor
    isp_vacuum: float                      # s
    number_of_engines: int
    reference_pressure: float = SEA_LEVEL_PRESSURE   # Pa (pressão a que thrust_sea_level foi medida)

    def __post_init__(self):
        values = (
            self.thrust_sea_level, self.thrust_vacuum,
            self.isp_vacuum, self.number_of_engines, self.reference_pressure
        )

        if not all(isfinite(value) for value in values):
            raise ValueError("All engine parameters must be finite.")

        if min(values) <= 0:
            raise ValueError("All engine parameters must be positive.")

        if self.thrust_vacuum <= self.thrust_sea_level:
            raise ValueError("Vacuum thrust must be greater than sea-level thrust.")

        if int(self.number_of_engines) != self.number_of_engines:
            raise ValueError("Number of engines must be an integer.")

    # ------------------------------------------
    # Propriedades derivadas (por motor)
    # ------------------------------------------
    @property
    def exit_area(self):
        """Área de saída da tubeira [m^2] por motor."""
        return (self.thrust_vacuum - self.thrust_sea_level) / self.reference_pressure

    @property
    def exhaust_velocity(self):
        """Velocidade efetiva de escape no vácuo [m/s]."""
        return self.isp_vacuum * STANDARD_GRAVITY

    @property
    def mass_flow_per_engine(self):
        """Caudal mássico nominal [kg/s] por motor."""
        return self.thrust_vacuum / self.exhaust_velocity

    # ------------------------------------------
    # Validação das entradas de funcionamento
    # ------------------------------------------
    def _active_engines(self, throttle, engines_active):
        if not isfinite(throttle) or not 0.0 <= throttle <= 1.0:
            raise ValueError("Throttle must be between 0 and 1.")

        if engines_active is None:
            return int(self.number_of_engines)

        if not (0 <= engines_active <= self.number_of_engines) or int(engines_active) != engines_active:
            raise ValueError("Active engines must be an integer between 0 and the number of engines.")

        return int(engines_active)

    # ------------------------------------------
    # Funcionamento
    # ------------------------------------------
    def thrust(self, ambient_pressure, throttle=1.0, engines_active=None):
        """Tração total [N] à pressão ambiente dada [Pa]."""
        if not isfinite(ambient_pressure) or ambient_pressure < 0:
            raise ValueError("Ambient pressure must be finite and non-negative.")

        active = self._active_engines(throttle, engines_active)

        thrust_per_engine = throttle * self.thrust_vacuum - ambient_pressure * self.exit_area

        return active * max(0.0, thrust_per_engine)

    def mass_flow_rate(self, throttle=1.0, engines_active=None):
        """Caudal mássico total [kg/s]."""
        active = self._active_engines(throttle, engines_active)

        return active * throttle * self.mass_flow_per_engine

    def operating_point(self, ambient_pressure, throttle=1.0, engines_active=None):
        """Tração e caudal coerentes entre si, para a mesma pressão, estrangulamento e n.º de motores."""
        return EngineOutput(
            thrust=self.thrust(ambient_pressure, throttle, engines_active),
            mass_flow_rate=self.mass_flow_rate(throttle, engines_active)
        )

    def specific_impulse(self, ambient_pressure, throttle=1.0):
        """Isp efetivo [s] nas condições dadas (útil para comparar com os valores publicados)."""
        if throttle <= 0:
            raise ValueError("Throttle must be positive to compute the specific impulse.")

        # Tração e caudal de um único motor (o n.º de motores cancela-se)
        output = self.operating_point(ambient_pressure, throttle, engines_active=1)

        return output.thrust / (output.mass_flow_rate * STANDARD_GRAVITY)
