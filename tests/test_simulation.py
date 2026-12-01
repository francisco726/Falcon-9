"""Testes da simulação. Correr a partir da raiz do projeto:  pytest"""

from dataclasses import replace

import numpy as np
import pytest

from analysis.metrics import compute_metrics
from analysis.validation import (
    Comparison, compare_curves, compare_events, format_comparison, load_flight_csv
)
from config.mission import STARLINK_MISSION, RealFlightReference
from models.vehicle import MassBudget, create_falcon9_first_stage
from simulation.ascent import AscentProgram
from simulation.integrator import simulate


@pytest.fixture(scope="module")
def vehicle():
    return create_falcon9_first_stage()


@pytest.fixture(scope="module")
def base(vehicle):
    mission = STARLINK_MISSION
    result = simulate(vehicle, mission.masses, mission.program, max_time=mission.max_time)
    return result, compute_metrics(result, vehicle)


def test_stops_at_meco_with_burnout_mass(base):
    result, _ = base
    assert result.stop_reason == "meco"
    assert result.mass[-1] == pytest.approx(STARLINK_MISSION.masses.burnout_mass, rel=1e-9)


def test_mass_decreases_monotonically(base):
    result, _ = base
    assert np.all(np.diff(result.mass) <= 0)


def test_liftoff_thrust_to_weight(base):
    _, metrics = base
    assert 1.3 < metrics.thrust_to_weight_liftoff < 1.5


def test_starts_vertical_then_turns(base):
    result, _ = base
    early = result.t < 8.0
    assert np.all(np.abs(result.vx[early]) < 1e-6)               # subida vertical
    assert result.vx[-1] > 0 and result.y[-1] > 0                # depois ganha alcance


def test_delta_v_budget_closes(base):
    _, metrics = base
    budget = metrics.delta_v
    assert abs(budget.closure_error) < 1.0                        # m/s: erro numérico do integral
    assert budget.gravity_loss > budget.drag_loss > 0
    assert budget.final_speed < budget.ideal_vacuum


def test_throttle_within_limits(base):
    result, _ = base
    assert result.throttle.min() >= STARLINK_MISSION.program.min_throttle - 1e-12
    assert result.throttle.max() <= 1.0 + 1e-12


def test_g_limit_is_respected_and_changes_result(vehicle):
    mission = STARLINK_MISSION
    free = simulate(vehicle, mission.masses, replace(mission.program, g_limit=None))
    limited = simulate(vehicle, mission.masses, replace(mission.program, g_limit=4.0))
    assert limited.g_load.max() <= 4.0 + 1e-6
    assert free.g_load.max() > limited.g_load.max()
    assert limited.t[-1] > free.t[-1]                              # estrangular alonga a queima


def test_max_q_is_in_the_lower_atmosphere(base):
    _, metrics = base
    assert 10e3 < metrics.max_q.dynamic_pressure < 60e3           # Pa
    assert metrics.max_q.altitude < 20e3
    assert metrics.max_q.time < metrics.meco.time


def test_zero_drag_gives_zero_drag_loss(vehicle):
    mission = STARLINK_MISSION
    no_drag = replace(vehicle, cd_table=tuple(0.0 for _ in vehicle.cd_table))
    result = simulate(no_drag, mission.masses, mission.program)
    assert compute_metrics(result, no_drag).delta_v.drag_loss == pytest.approx(0.0, abs=1e-9)


def test_mass_is_an_input(vehicle):
    mission = STARLINK_MISSION
    lighter = MassBudget(initial_mass=mission.masses.initial_mass - 20000, propellant_mass=mission.masses.propellant_mass)
    base_run = simulate(vehicle, mission.masses, mission.program)
    light_run = simulate(vehicle, lighter, mission.program)
    assert light_run.speed[-1] > base_run.speed[-1]               # menos massa inerte -> mais velocidade


def test_program_validation():
    with pytest.raises(ValueError):
        AscentProgram(throttle_times=(0.0, 10.0), throttle_values=(1.0,))
    with pytest.raises(ValueError):
        AscentProgram(min_throttle=0.0)
    with pytest.raises(ValueError):
        AscentProgram(g_limit=-1.0)


def test_compare_events_handles_missing_reference(base):
    _, metrics = base
    rows = compare_events(metrics, RealFlightReference())
    assert all(row.real is None and row.percent_error is None for row in rows)
    assert "n/d" in format_comparison(rows)


def test_compare_events_percent_error():
    row = Comparison("x", "s", simulated=110.0, real=100.0)
    assert row.error == pytest.approx(10.0)
    assert row.percent_error == pytest.approx(10.0)


def test_flight_csv_and_curve_error(base, tmp_path):
    result, _ = base
    times = np.arange(10.0, 150.0, 10.0)
    csv = tmp_path / "flight.csv"
    lines = ["t_s,altitude_km,speed_kmh"]
    lines += [f"{t},{np.interp(t, result.t, result.y) / 1e3},{np.interp(t, result.t, result.speed) * 3.6}" for t in times]
    csv.write_text("\n".join(lines))

    flight = load_flight_csv(csv)
    errors = compare_curves(result, flight)
    assert errors["points"] == len(times)
    assert errors["altitude_rmse_m"] < 1.0 and errors["speed_rmse_ms"] < 0.01   # mesmos dados -> erro ~0


def test_flight_csv_rejects_bad_files(tmp_path):
    csv = tmp_path / "bad.csv"
    csv.write_text("t_s,altitude_km\n1,2\n")
    with pytest.raises(ValueError):
        load_flight_csv(csv)
