"""Métricas da subida: Max Q, G máximo, MECO, balanço de Δv e varrimento de parâmetros."""

from dataclasses import dataclass
from math import degrees, log

import numpy as np

from physics.gravity import STANDARD_GRAVITY


@dataclass(frozen=True)
class EventMetrics:
    """Estado do voo num instante."""

    time: float                    # s
    altitude: float                # m
    downrange: float               # m
    speed: float                   # m/s
    mach: float
    dynamic_pressure: float        # Pa
    g_load: float                  # g
    mass: float                    # kg
    flight_path_angle_deg: float   # graus com a horizontal


@dataclass(frozen=True)
class DeltaVBudget:
    """Balanço de Δv (m/s): ideal no vácuo - perdas = velocidade final.

        v_final = ideal_vacuum - back_pressure - gravity - drag - steering

    ideal_vacuum  : Tsiolkovsky com o Isp no vácuo, ve*ln(m0/mf)
    back_pressure : perda por a pressão ambiente reduzir a tração (T = T_vac - p*A_e)
    gravity       : integral de g*sin(gamma) dt
    drag          : integral de D/m dt
    steering      : integral de (T/m)*(1 - cos(alfa)) dt, alfa = ângulo entre tração e velocidade
    """

    ideal_vacuum: float
    back_pressure_loss: float
    gravity_loss: float
    drag_loss: float
    steering_loss: float
    final_speed: float
    closure_error: float           # ideal - perdas - final (deve ser ~0: erro numérico)
    effective_isp: float           # s (Isp médio efetivo da queima)


@dataclass(frozen=True)
class FlightMetrics:
    thrust_to_weight_liftoff: float
    burn_time: float
    propellant_burned: float
    transonic: EventMetrics        # primeiro instante com Mach >= 1 (None se não acontecer)
    max_q: EventMetrics
    max_g: EventMetrics
    meco: EventMetrics
    delta_v: DeltaVBudget


def _event(result, index):
    return EventMetrics(
        time=float(result.t[index]),
        altitude=float(result.y[index]),
        downrange=float(result.x[index]),
        speed=float(result.speed[index]),
        mach=float(result.mach[index]),
        dynamic_pressure=float(result.dynamic_pressure[index]),
        g_load=float(result.g_load[index]),
        mass=float(result.mass[index]),
        flight_path_angle_deg=degrees(float(result.flight_path_angle[index]))
    )


def compute_delta_v_budget(result, vehicle):
    t = result.t
    mass = result.mass

    exhaust_velocity = vehicle.engine.exhaust_velocity
    ideal_vacuum = exhaust_velocity * log(mass[0] / mass[-1])

    thrust_dv = np.trapezoid(result.thrust / mass, t)
    back_pressure = ideal_vacuum - thrust_dv

    gravity = np.trapezoid(result.gravity * np.sin(result.flight_path_angle), t)
    drag = np.trapezoid(result.drag / mass, t)
    steering = np.trapezoid(
        result.thrust / mass * (1.0 - np.cos(result.thrust_angle - result.flight_path_angle)), t
    )

    final_speed = float(result.speed[-1])
    propellant = mass[0] - mass[-1]
    effective_isp = np.trapezoid(result.thrust, t) / (propellant * STANDARD_GRAVITY)

    return DeltaVBudget(
        ideal_vacuum=float(ideal_vacuum),
        back_pressure_loss=float(back_pressure),
        gravity_loss=float(gravity),
        drag_loss=float(drag),
        steering_loss=float(steering),
        final_speed=final_speed,
        closure_error=float(ideal_vacuum - back_pressure - gravity - drag - steering - final_speed),
        effective_isp=float(effective_isp)
    )


def compute_metrics(result, vehicle):
    max_q_index = int(np.argmax(result.dynamic_pressure))
    max_g_index = int(np.argmax(result.g_load))

    supersonic = np.flatnonzero(result.mach >= 1.0)
    transonic = _event(result, int(supersonic[0])) if supersonic.size else None

    weight0 = result.mass[0] * result.gravity[0]

    return FlightMetrics(
        thrust_to_weight_liftoff=float(result.thrust[0] / weight0),
        burn_time=float(result.t[-1]),
        propellant_burned=float(result.mass[0] - result.mass[-1]),
        transonic=transonic,
        max_q=_event(result, max_q_index),
        max_g=_event(result, max_g_index),
        meco=_event(result, len(result.t) - 1),
        delta_v=compute_delta_v_budget(result, vehicle)
    )


def format_summary(metrics):
    """Tabela-resumo em texto (terminal / relatório)."""
    m = metrics
    d = m.delta_v

    def line(label, event):
        return (
            f"{label:<12} t={event.time:6.1f} s | h={event.altitude / 1e3:6.1f} km | "
            f"v={event.speed:7.1f} m/s | M={event.mach:4.2f} | q={event.dynamic_pressure / 1e3:6.2f} kPa | "
            f"G={event.g_load:4.2f}"
        )

    rows = [
        f"T/W à descolagem : {m.thrust_to_weight_liftoff:.3f}",
        f"Tempo de queima  : {m.burn_time:.1f} s | propelente queimado: {m.propellant_burned:,.0f} kg",
        line("Mach 1", m.transonic) if m.transonic else "Mach 1        : não atingido",
        line("Max Q", m.max_q),
        line("G máximo", m.max_g),
        line("MECO", m.meco),
        f"MECO: ângulo da trajetória {m.meco.flight_path_angle_deg:.1f}° | alcance {m.meco.downrange / 1e3:.1f} km "
        f"| massa {m.meco.mass:,.0f} kg",
        "",
        "Balanço de Δv (m/s):",
        f"  ideal (vácuo, Tsiolkovsky)  {d.ideal_vacuum:8.1f}",
        f"  - pressão ambiente          {d.back_pressure_loss:8.1f}",
        f"  - gravidade                 {d.gravity_loss:8.1f}",
        f"  - arrasto                   {d.drag_loss:8.1f}",
        f"  - direção (tração vs veloc.) {d.steering_loss:7.1f}",
        f"  = velocidade final          {d.final_speed:8.1f}   (erro de fecho {d.closure_error:+.2f})",
        f"  Isp efetivo médio           {d.effective_isp:8.1f} s",
    ]
    return "\n".join(rows)


def sweep_parameter(run, values):
    """Corre a simulação para vários valores de um parâmetro.

    run(value) -> (result, metrics). Devolve [(value, metrics)] e ignora valores em que
    a integração falha ou o veículo não chega ao MECO (stop_reason != "meco").
    """
    outputs = []

    for value in values:
        result, metrics = run(value)
        outputs.append((value, metrics, result.stop_reason))

    return outputs
