"""Análise em linha de comandos: corre a subida, imprime as métricas e grava os gráficos em results/.

    python main.py --cli              # abre os gráficos
    python main.py --cli --no-show    # só grava os PNG em results/
"""

from dataclasses import replace
from pathlib import Path

from analysis import plots, validation
from analysis.metrics import compute_metrics, format_summary, sweep_parameter
from config.mission import STARLINK_MISSION
from models.vehicle import create_falcon9_first_stage
from simulation.integrator import simulate


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FLIGHT_CSV = ROOT / "data" / "real_flight.csv"


def run(vehicle, mission, program=None):
    result = simulate(vehicle, mission.masses, program or mission.program, max_time=mission.max_time)
    return result, compute_metrics(result, vehicle)


def scaled_cd(vehicle, factor):
    return replace(vehicle, cd_table=tuple(cd * factor for cd in vehicle.cd_table))


def main(show=True):
    SHOW = show
    vehicle = create_falcon9_first_stage()
    mission = STARLINK_MISSION

    # ---------- Caso base ----------
    result, metrics = run(vehicle, mission)
    print(f"\n=== {mission.name} ===")
    print(f"Massa à descolagem: {mission.masses.initial_mass:,.0f} kg | massa no MECO: {mission.masses.burnout_mass:,.0f} kg")
    print(f"Paragem: {result.stop_reason}\n")
    print(format_summary(metrics))

    plots.plot_overview(result, metrics, RESULTS / "overview.png", SHOW)
    plots.plot_trajectory(result, metrics, RESULTS / "trajectory.png", SHOW)
    plots.plot_delta_v_budget(metrics.delta_v, RESULTS / "delta_v_budget.png", SHOW)

    # ---------- Comparação com os dados reais ----------
    print("\n=== Comparação com a missão real ===")
    print(validation.format_comparison(validation.compare_events(metrics, mission.reference)))

    if FLIGHT_CSV.exists():
        flight = validation.load_flight_csv(FLIGHT_CSV)
        print("\nErro nas curvas:", validation.compare_curves(result, flight))
        plots.plot_comparison(result, flight, RESULTS / "comparison.png", SHOW)
    else:
        print(f"\n(sem {FLIGHT_CSV.name}: coloque lá a telemetria para comparar as curvas)")

    # ---------- Sensibilidade ----------
    print("\n=== Sensibilidade ao Cd (fator sobre a tabela) ===")
    cd_factors = (0.6, 0.8, 1.0, 1.2, 1.4)
    cd_runs = sweep_parameter(lambda f: run(scaled_cd(vehicle, f), mission), cd_factors)
    for factor, m, reason in cd_runs:
        print(f"  x{factor:.1f}: Max Q {m.max_q.dynamic_pressure / 1e3:5.1f} kPa | MECO h={m.meco.altitude / 1e3:5.1f} km "
              f"v={m.meco.speed:6.1f} m/s | perda por arrasto {m.delta_v.drag_loss:5.1f} m/s")
    plots.plot_sensitivity("Fator sobre o Cd", cd_factors, cd_runs, RESULTS / "sensitivity_cd.png", SHOW)

    print("\n=== Sensibilidade ao pitch kick [graus] ===")
    kicks = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
    kick_runs = sweep_parameter(
        lambda k: run(vehicle, mission, replace(mission.program, kick_angle_deg=k)), kicks
    )
    for kick, m, reason in kick_runs:
        print(f"  {kick:4.2f}°: {reason:<6} | MECO h={m.meco.altitude / 1e3:6.1f} km v={m.meco.speed:6.1f} m/s "
              f"γ={m.meco.flight_path_angle_deg:6.1f}°")
    plots.plot_sensitivity("Pitch kick [°]", kicks, kick_runs, RESULTS / "sensitivity_kick.png", SHOW)

    # ---------- Efeito do limite de aceleração ----------
    free_result, free_metrics = run(vehicle, mission, replace(mission.program, g_limit=None))
    print("\n=== Sem limite de aceleração (g_limit = None) ===")
    print(f"  G máximo {free_metrics.max_g.g_load:.2f} g | MECO em t = {free_metrics.meco.time:.1f} s "
          f"(com limite: {metrics.max_g.g_load:.2f} g, t = {metrics.meco.time:.1f} s)")
