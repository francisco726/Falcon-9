"""Guiagem da subida: ângulo da tração, estrangulamento e motores ligados em cada instante.

A pasta physics só calcula forças. Quem decide PARA ONDE aponta a tração, QUANTO se estrangula
e QUANTOS motores estão ligados é este módulo.

Programa de voo (gravity turn):
  1. 0 -> vertical_time            : subida vertical (tração a 90°).
  2. kick_duration seguintes       : pitch kick (tração inclinada kick_angle_deg da vertical).
  3. depois, durante blend_time    : transição suave para "tração alinhada com a velocidade".
  4. a seguir                      : gravity turn (tração segue a velocidade, ângulo de ataque ~ 0).
"""

from dataclasses import dataclass
from math import atan2, hypot, isfinite, pi, radians

import numpy as np

from physics.gravity import STANDARD_GRAVITY


@dataclass(frozen=True)
class AscentProgram:
    # --- Ângulo da tração ---
    vertical_time: float = 8.0                  # s de subida vertical
    kick_angle_deg: float = 1.0                 # graus de inclinação em relação à vertical (pitch kick)
    kick_duration: float = 5.0                  # s com a tração inclinada
    blend_time: float = 8.0                     # s para passar da inclinação fixa ao gravity turn
    min_speed_for_turn: float = 1.0             # m/s: abaixo disto não há direção de velocidade fiável

    # --- Estrangulamento ---
    # Tabela tempo -> fração de tração (interpolação linear). Por defeito, plena tração.
    throttle_times: tuple = (0.0, 1000.0)
    throttle_values: tuple = (1.0, 1.0)
    g_limit: float = None                       # limite de aceleração de tração [g]; None = sem limite
    min_throttle: float = 0.4                   # estrangulamento mínimo do motor (hipótese)

    # --- Motores ligados ---
    # ((t, n), ...): a partir de t estão ligados n motores. Vazio = todos ligados.
    engine_schedule: tuple = ()

    def __post_init__(self):
        values = (
            self.vertical_time, self.kick_angle_deg, self.kick_duration,
            self.blend_time, self.min_speed_for_turn, self.min_throttle
        )

        if not all(isfinite(value) for value in values):
            raise ValueError("Program parameters must be finite.")

        if min(self.vertical_time, self.kick_duration, self.min_speed_for_turn) < 0 or self.blend_time <= 0:
            raise ValueError("Times must be non-negative (blend_time positive).")

        if not 0.0 < self.min_throttle <= 1.0:
            raise ValueError("Minimum throttle must be in (0, 1].")

        if len(self.throttle_times) != len(self.throttle_values) or len(self.throttle_times) == 0:
            raise ValueError("Throttle table must have matching, non-empty time and value lists.")

        if np.any(np.diff(self.throttle_times) <= 0):
            raise ValueError("Throttle table times must be strictly increasing.")

        if np.any(np.asarray(self.throttle_values) < 0) or np.any(np.asarray(self.throttle_values) > 1):
            raise ValueError("Throttle table values must be between 0 and 1.")

        if self.g_limit is not None and not (isfinite(self.g_limit) and self.g_limit > 0):
            raise ValueError("g_limit must be positive or None.")

    # ------------------------------------------
    # Motores ligados
    # ------------------------------------------
    def engines_active(self, t, total_engines):
        active = total_engines

        for start_time, number in self.engine_schedule:
            if t >= start_time:
                active = number

        return int(min(active, total_engines))

    # ------------------------------------------
    # Ângulo da tração (com a horizontal)
    # ------------------------------------------
    def thrust_angle(self, t, vx, vy):
        programmed = pi / 2 - radians(self.kick_angle_deg)

        if t < self.vertical_time:
            return pi / 2

        kick_end = self.vertical_time + self.kick_duration
        speed = hypot(vx, vy)

        if t < kick_end or speed < self.min_speed_for_turn:
            return programmed

        flight_path_angle = atan2(vy, vx)
        weight = min(1.0, (t - kick_end) / self.blend_time)

        return (1.0 - weight) * programmed + weight * flight_path_angle

    # ------------------------------------------
    # Estrangulamento
    # ------------------------------------------
    def throttle(self, t, engine, ambient_pressure, mass, engines_active):
        """Fração de tração (0..1): mínimo entre a tabela temporal e o limite de aceleração."""
        throttle = float(np.interp(t, self.throttle_times, self.throttle_values))

        if self.g_limit is not None and engines_active > 0:
            target_thrust = self.g_limit * mass * STANDARD_GRAVITY
            # T = n * (throttle * T_vac - p * A_e)  ->  throttle = (T/n + p * A_e) / T_vac
            throttle_for_limit = (
                (target_thrust / engines_active + ambient_pressure * engine.exit_area)
                / engine.thrust_vacuum
            )
            throttle = min(throttle, throttle_for_limit)

        return float(np.clip(throttle, self.min_throttle, 1.0))
