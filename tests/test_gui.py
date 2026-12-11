"""Testes da ponte GUI <-> solver (sem Qt) e um teste de fumo da janela (só se o PySide6 estiver instalado)."""

import os

import pytest

from gui import runner


def test_runner_produces_consistent_gui_data():
    data = runner.to_gui_data(runner.run_simulation(runner.default_inputs()))
    n = len(data["time_s"])

    numeric_lists = [k for k, v in data.items() if isinstance(v, list) and len(v) == n]
    assert {"time_s", "altitude_m", "velocity_m_s", "mach", "mass_kg", "thrust_N", "dynamic_pressure_Pa"} <= set(numeric_lists)
    assert data["stop_reason"] == "meco"
    assert data["events"]["MECO"] == pytest.approx(data["time_s"][-1])
    assert 0 < data["events"]["Max Q"] < data["events"]["MECO"]
    assert all(0.0 <= x <= 1.0 and 0.0 <= y <= 1.0 for x, y in data["trajectory_xy"])
    assert "Balanço de Δv" in data["summary_text"]
    assert {"ambient_pressure_Pa", "engines_active", "chamber_pressure_Pa", "exit_pressure_Pa"} <= set(numeric_lists)
    assert max(data["chamber_pressure_Pa"]) == pytest.approx(runner.default_nozzle().nominal_chamber_pressure)


def test_runner_mass_is_an_input():
    base = runner.default_inputs()
    lighter = runner.SimulationInputs(**{**base.__dict__, "initial_mass": base.initial_mass - 20000})

    speed_base = runner.run_simulation(base).result.speed[-1]
    speed_light = runner.run_simulation(lighter).result.speed[-1]
    assert speed_light > speed_base


def test_runner_rejects_invalid_inputs():
    base = runner.default_inputs()

    with pytest.raises(ValueError):
        runner.run_simulation(runner.SimulationInputs(**{**base.__dict__, "propellant_burned": base.initial_mass}))

    with pytest.raises(ValueError):
        runner.run_simulation(runner.SimulationInputs(**{**base.__dict__, "cd_factor": 0.0}))


def test_runner_stops_if_thrust_to_weight_below_one():
    base = runner.default_inputs()
    heavy = runner.SimulationInputs(**{**base.__dict__, "initial_mass": 800000, "propellant_burned": 100000})
    assert runner.run_simulation(heavy).result.stop_reason == "ground"


def test_window_runs_a_full_flight():
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PySide6.QtWidgets import QApplication
    from gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.run_simulation()
    assert window.timer.isActive()

    window.skip_to_end()
    assert not window.timer.isActive()
    assert "MECO" in window.status.text()
    assert window.metrics["Mission time"].val.text() == f"{window._t[-1]:.1f}"
    assert window.export.isEnabled()

    last = len(window._t) - 1
    assert window.engine_view.stats["Throttle"].value.text() == f"{window.results['throttle'][last] * 100:.0f}"
    assert window.engine_view.stats["Ambient pressure"].value.text() == f"{window.results['ambient_pressure_Pa'][last] / 1e3:.2f}"

    window.reset()
    assert window.results is None and window.metrics["Altitude"].val.text() == "—"
    assert window.engine_view.stats["Expansion"].value.text().startswith("OVER")        # ponto de projeto ao nível do mar
