"""Comparação da simulação com os dados reais da missão.

Dois tipos de comparação:
  1. Eventos (Max Q, MECO): valores pontuais de config/mission.py (RealFlightReference).
  2. Curvas: ficheiro CSV (data/real_flight.csv) com a telemetria lida da transmissão.

Formato do CSV (colunas aceites; basta uma de cada grupo):
  tempo       : t_s
  altitude    : altitude_km  ou  altitude_m
  velocidade  : speed_kmh    ou  speed_ms
"""

from dataclasses import dataclass
from math import isfinite

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Comparison:
    name: str
    unit: str
    simulated: float
    real: float                    # None se ainda não preenchido

    @property
    def error(self):
        return None if self.real is None else self.simulated - self.real

    @property
    def percent_error(self):
        if self.real is None or self.real == 0:
            return None
        return 100.0 * (self.simulated - self.real) / self.real


def compare_events(metrics, reference):
    """Lista de comparações entre as métricas simuladas e os valores reais."""
    pairs = (
        ("Max Q: instante", "s", metrics.max_q.time, reference.max_q_time),
        ("Max Q: altitude", "m", metrics.max_q.altitude, reference.max_q_altitude),
        ("Max Q: velocidade", "m/s", metrics.max_q.speed, reference.max_q_speed),
        ("MECO: instante", "s", metrics.meco.time, reference.meco_time),
        ("MECO: altitude", "m", metrics.meco.altitude, reference.meco_altitude),
        ("MECO: velocidade", "m/s", metrics.meco.speed, reference.meco_speed),
        ("MECO: alcance", "m", metrics.meco.downrange, reference.meco_downrange),
        ("G máximo", "g", metrics.max_g.g_load, reference.max_g),
    )

    return [Comparison(name, unit, float(sim), real) for name, unit, sim, real in pairs]


def format_comparison(rows):
    lines = [f"{'Grandeza':<20}{'Simulado':>12}{'Real':>12}{'Erro':>12}{'Erro %':>9}"]

    for row in rows:
        real = "n/d" if row.real is None else f"{row.real:.1f}"
        error = "" if row.error is None else f"{row.error:+.1f}"
        percent = "" if row.percent_error is None else f"{row.percent_error:+.1f}%"
        lines.append(f"{row.name + ' [' + row.unit + ']':<20}{row.simulated:>12.1f}{real:>12}{error:>12}{percent:>9}")

    return "\n".join(lines)


def load_flight_csv(path):
    """Lê a telemetria real e devolve um DataFrame com t_s, altitude_m, speed_ms."""
    data = pd.read_csv(path)

    if "t_s" not in data:
        raise ValueError("CSV must have a 't_s' column.")

    if "altitude_m" in data:
        altitude = data["altitude_m"].to_numpy(dtype=float)
    elif "altitude_km" in data:
        altitude = data["altitude_km"].to_numpy(dtype=float) * 1000.0
    else:
        raise ValueError("CSV must have 'altitude_m' or 'altitude_km'.")

    if "speed_ms" in data:
        speed = data["speed_ms"].to_numpy(dtype=float)
    elif "speed_kmh" in data:
        speed = data["speed_kmh"].to_numpy(dtype=float) / 3.6
    else:
        raise ValueError("CSV must have 'speed_ms' or 'speed_kmh'.")

    flight = pd.DataFrame({"t_s": data["t_s"].to_numpy(dtype=float), "altitude_m": altitude, "speed_ms": speed})

    if not np.all(np.isfinite(flight.to_numpy())) or np.any(np.diff(flight["t_s"]) <= 0):
        raise ValueError("CSV values must be finite and 't_s' strictly increasing.")

    return flight


def compare_curves(result, flight):
    """Erro da simulação nos instantes da telemetria (só onde ambos existem, t <= t_MECO simulado)."""
    mask = flight["t_s"].to_numpy() <= result.t[-1]

    if not mask.any():
        raise ValueError("No telemetry points inside the simulated time range.")

    t = flight["t_s"].to_numpy()[mask]
    altitude_error = np.interp(t, result.t, result.y) - flight["altitude_m"].to_numpy()[mask]
    speed_error = np.interp(t, result.t, result.speed) - flight["speed_ms"].to_numpy()[mask]

    return {
        "points": int(mask.sum()),
        "altitude_rmse_m": float(np.sqrt(np.mean(altitude_error**2))),
        "speed_rmse_ms": float(np.sqrt(np.mean(speed_error**2))),
        "altitude_max_abs_error_m": float(np.max(np.abs(altitude_error))),
        "speed_max_abs_error_ms": float(np.max(np.abs(speed_error)))
    }
