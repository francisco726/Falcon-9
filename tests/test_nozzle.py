"""Testes do modelo da tubeira (physics/nozzle.py)."""

from math import pi, sqrt

import numpy as np
import pytest

from models.vehicle import create_falcon9_first_stage
from physics import nozzle
from physics.gravity import STANDARD_GRAVITY


@pytest.fixture(scope="module")
def engine():
    return create_falcon9_first_stage().engine


@pytest.fixture(scope="module")
def design(engine):
    return nozzle.NozzleDesign.from_engine(engine)


def test_known_isentropic_mach():
    # Tabelas isentrópicas (gamma = 1.4): A/A* = 2 -> M = 2.197 (supersónico) e 0.306 (subsónico)
    assert nozzle.mach_from_area_ratio(2.0, 1.4, supersonic=True) == pytest.approx(2.197, abs=1e-3)
    assert nozzle.mach_from_area_ratio(2.0, 1.4, supersonic=False) == pytest.approx(0.306, abs=1e-3)
    assert nozzle.mach_from_area_ratio(1.0, 1.4) == 1.0


def test_area_ratio_roundtrip():
    for ratio in (1.5, 4.0, 16.0):
        mach = nozzle.mach_from_area_ratio(ratio, 1.2)
        assert nozzle.area_ratio(mach, 1.2) == pytest.approx(ratio, rel=1e-9)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        nozzle.mach_from_area_ratio(0.5, 1.2)
    with pytest.raises(ValueError):
        nozzle.ExhaustGas(gamma=1.0)
    with pytest.raises(ValueError):
        nozzle.ExhaustGas(molar_mass=0.0)


def test_design_closes_with_engine_data(design, engine):
    # O modelo reproduz a tração no vácuo, o caudal e a área de saída do Engine
    assert design.exit_area == pytest.approx(engine.exit_area)
    assert design.exit_area / design.throat_area == pytest.approx(design.expansion_ratio)
    assert design.nominal_chamber_pressure * design.throat_area * design.thrust_coefficient_vacuum == pytest.approx(engine.thrust_vacuum, rel=1e-9)
    assert design.nominal_chamber_pressure * design.throat_area / design.c_star == pytest.approx(engine.mass_flow_per_engine, rel=1e-9)


def test_independent_thrust_check(design, engine):
    # F = mdot*ue + (pe - pa)*Ae calculada a partir do escoamento (ue vem da energia, não do Isp)
    for throttle, pa in ((1.0, 0.0), (1.0, 101325.0), (0.7, 30000.0), (0.4, 5000.0)):
        s = design.state(throttle, pa)
        momentum_thrust = s.mass_flow * s.exit_velocity + (s.exit_pressure - pa) * design.exit_area
        assert momentum_thrust == pytest.approx(engine.thrust(pa, throttle, engines_active=1), rel=2e-3)
        assert s.thrust == pytest.approx(engine.thrust(pa, throttle, engines_active=1), rel=1e-9)


def test_chamber_conditions_are_plausible(design):
    # Ordem de grandeza (Merlin 1D publicado: ~10 MPa e ~3500 K de temperatura de chama)
    assert 8e6 < design.nominal_chamber_pressure < 15e6
    assert 2800 < design.chamber_temperature < 3800
    assert 3.0 < design.exit_mach < 4.0


def test_throttle_scales_pressure_not_temperature(design):
    full, part = design.fields(1.0), design.fields(0.5)
    assert np.allclose(part["pressure"], 0.5 * full["pressure"])
    assert np.allclose(part["density"], 0.5 * full["density"])
    assert np.allclose(part["temperature"], full["temperature"])
    assert np.allclose(part["mach"], full["mach"])


def test_fields_are_monotonic_through_the_nozzle(design):
    f = design.fields(1.0)
    i = design.geometry.throat_index
    assert design.mach[i] == pytest.approx(1.0, abs=2e-2)
    assert np.all(np.diff(f["temperature"]) <= 1e-9)           # arrefece sempre ao longo do escoamento
    assert np.all(np.diff(f["pressure"]) <= 1e-6)
    assert np.all(np.diff(f["velocity"]) >= -1e-9)
    assert f["pressure"][0] == pytest.approx(design.nominal_chamber_pressure, rel=0.05)


def test_geometry_matches_engine(design):
    g = design.geometry
    assert g.r[g.throat_index] == pytest.approx(sqrt(design.throat_area / pi), rel=1e-2)
    assert g.r[-1] == pytest.approx(sqrt(design.exit_area / pi), rel=1e-9)
    assert np.all(np.diff(g.x) > 0)


def test_expansion_state_follows_ambient_pressure(design):
    sea_level = design.state(1.0, 101325.0)
    high = design.state(1.0, 2000.0)
    vacuum = design.state(1.0, 0.0)

    assert sea_level.expansion == "overexpanded" and not sea_level.separation_risk
    assert high.expansion == "underexpanded" and high.pressure_ratio > 1.0
    assert vacuum.expansion == "underexpanded" and vacuum.pressure_ratio == float("inf")
    assert design.state(0.4, 101325.0).separation_risk                  # estrangulado ao nível do mar
    assert design.state(1.0, design.state(1.0, 0.0).exit_pressure).expansion == "matched"


def test_state_rejects_invalid_inputs(design):
    with pytest.raises(ValueError):
        design.state(1.2, 1e5)
    with pytest.raises(ValueError):
        design.state(1.0, -1.0)
