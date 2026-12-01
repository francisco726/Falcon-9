"""Gráficos da simulação (matplotlib). Cada função grava um PNG em 'path' e devolve a figura.

Estilo: fundo branco, linhas de 2 pt, grelha discreta, texto em cinzento escuro (nunca na cor da série),
cores da paleta validada (azul = simulação, laranja = dados reais). O laranja tem pouco contraste
sobre o branco, por isso há sempre legenda e a série real usa pontos/traço diferente.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
BLUE = "#257de0"                   # simulação
ORANGE = "#f47230"                 # dados reais
GRAY = "#9c9c9c"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT_SECONDARY, "axes.titlecolor": TEXT,
    "xtick.color": TEXT_SECONDARY, "ytick.color": TEXT_SECONDARY, "text.color": TEXT,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 11, "axes.titleweight": "normal", "axes.titlelocation": "left",
    "font.size": 10, "legend.frameon": False, "lines.linewidth": 2.0,
})


def _save(fig, path, show):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig


def _mark_events(ax, metrics, label=False):
    for time, name in ((metrics.max_q.time, "Max Q"), (metrics.meco.time, "MECO")):
        ax.axvline(time, color=GRAY, linestyle="--", linewidth=1.0, zorder=1)

        if label:
            ax.annotate(name, (time, 1.0), xycoords=("data", "axes fraction"), xytext=(3, -4),
                        textcoords="offset points", ha="left", va="top", fontsize=8, color=TEXT_SECONDARY)


def plot_overview(result, metrics, path, show=False):
    """Painel com as grandezas principais da subida em função do tempo."""
    panels = (
        ("Altitude [km]", result.y / 1e3),
        ("Velocidade [m/s]", result.speed),
        ("Fator de carga [g]", result.g_load),
        ("Pressão dinâmica q [kPa]", result.dynamic_pressure / 1e3),
        ("Número de Mach", result.mach),
        ("Estrangulamento [% da tração máx.]", result.throttle * 100.0),
    )

    fig, axes = plt.subplots(3, 2, figsize=(10, 9), sharex=True)

    for index, (ax, (title, values)) in enumerate(zip(axes.ravel(), panels)):
        ax.plot(result.t, values, color=BLUE)
        ax.set_title(title)
        _mark_events(ax, metrics, label=(index == 0))

    # Marcadores nos extremos relevantes
    axes[0, 1].plot(metrics.meco.time, metrics.meco.speed, "o", color=BLUE, markersize=6, markeredgecolor=SURFACE, markeredgewidth=2)
    # Ordem dos painéis: (0,0) altitude | (0,1) velocidade | (1,0) fator de carga | (1,1) q | (2,0) Mach | (2,1) estrangulamento
    axes[1, 1].plot(metrics.max_q.time, metrics.max_q.dynamic_pressure / 1e3, "o", color=BLUE, markersize=6, markeredgecolor=SURFACE, markeredgewidth=2)
    axes[1, 1].annotate(f"{metrics.max_q.dynamic_pressure / 1e3:.1f} kPa", (metrics.max_q.time, metrics.max_q.dynamic_pressure / 1e3),
                        xytext=(8, -2), textcoords="offset points", fontsize=9, color=TEXT)
    axes[1, 0].plot(metrics.max_g.time, metrics.max_g.g_load, "o", color=BLUE, markersize=6, markeredgecolor=SURFACE, markeredgewidth=2)
    axes[1, 0].annotate(f"{metrics.max_g.g_load:.2f} g", (metrics.max_g.time, metrics.max_g.g_load),
                        xytext=(-8, 8), textcoords="offset points", ha="right", fontsize=9, color=TEXT)

    for ax in axes[-1]:
        ax.set_xlabel("Tempo [s]")

    axes[2, 1].set_ylim(0, 110)
    fig.tight_layout()
    return _save(fig, path, show)


def plot_trajectory(result, metrics, path, show=False):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(result.x / 1e3, result.y / 1e3, color=BLUE)

    for event, name in ((metrics.max_q, "Max Q"), (metrics.meco, "MECO")):
        ax.plot(event.downrange / 1e3, event.altitude / 1e3, "o", color=BLUE, markersize=7, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.annotate(f"{name} (t = {event.time:.0f} s)", (event.downrange / 1e3, event.altitude / 1e3),
                    xytext=(8, -4), textcoords="offset points", fontsize=9, color=TEXT)

    ax.set_xlabel("Distância horizontal [km]")
    ax.set_ylabel("Altitude [km]")
    ax.set_title("Trajetória (plano vertical, Terra plana)")
    fig.tight_layout()
    return _save(fig, path, show)


def plot_delta_v_budget(budget, path, show=False):
    """Cascata: Δv ideal no vácuo, perdas e velocidade final."""
    losses = (
        ("Pressão\nambiente", budget.back_pressure_loss),
        ("Gravidade", budget.gravity_loss),
        ("Arrasto", budget.drag_loss),
        ("Direção", budget.steering_loss),
    )

    fig, ax = plt.subplots(figsize=(8, 4.5))
    level = budget.ideal_vacuum
    ax.bar(0, level, color=BLUE, width=0.7)
    ax.annotate(f"{level:,.0f}", (0, level), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)

    for i, (name, loss) in enumerate(losses, start=1):
        ax.bar(i, loss, bottom=level - loss, color=GRAY, width=0.7)
        label = f"−{loss:,.0f}" if loss >= 0.5 else "≈ 0"
        ax.annotate(label, (i, level), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)
        level -= loss

    last = len(losses) + 1
    ax.bar(last, budget.final_speed, color=BLUE, width=0.7)
    ax.annotate(f"{budget.final_speed:,.0f}", (last, budget.final_speed), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)

    ax.set_xticks(range(last + 1))
    ax.set_xticklabels(["Δv ideal\n(vácuo)"] + [name for name, _ in losses] + ["Velocidade\nno MECO"])
    ax.set_ylabel("Δv [m/s]")
    ax.set_title("Balanço de Δv até ao MECO")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return _save(fig, path, show)


def plot_comparison(result, flight, path, show=False):
    """Simulação (linha azul) sobre a telemetria real (pontos laranja)."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    for ax, simulated, real, title in (
        (axes[0], result.y / 1e3, flight["altitude_m"] / 1e3, "Altitude [km]"),
        (axes[1], result.speed, flight["speed_ms"], "Velocidade [m/s]"),
    ):
        ax.plot(result.t, simulated, color=BLUE, label="Simulação")
        ax.plot(flight["t_s"], real, "o", color=ORANGE, markersize=5, label="Transmissão (real)")
        ax.set_title(title)
        ax.set_xlabel("Tempo [s]")
        ax.legend(loc="upper left")

    fig.tight_layout()
    return _save(fig, path, show)


def plot_sensitivity(parameter_label, values, outputs, path, show=False):
    """Efeito de um parâmetro no MECO: altitude, velocidade e ângulo da trajetória.

    outputs: [(value, metrics, stop_reason)] vindo de analysis.metrics.sweep_parameter.
    Só se desenham os casos que chegam ao MECO.
    """
    valid = [(value, m) for value, m, reason in outputs if reason == "meco"]

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    series = (
        ("Altitude no MECO [km]", [m.meco.altitude / 1e3 for _, m in valid]),
        ("Velocidade no MECO [m/s]", [m.meco.speed for _, m in valid]),
        ("Ângulo da trajetória no MECO [°]", [m.meco.flight_path_angle_deg for _, m in valid]),
    )

    for ax, (title, ys) in zip(axes, series):
        ax.plot([v for v, _ in valid], ys, "o-", color=BLUE, markersize=6, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.set_title(title)
        ax.set_xlabel(parameter_label)

    skipped = len(outputs) - len(valid)

    if skipped:
        fig.text(0.99, 0.01, f"{skipped} caso(s) sem MECO (o veículo cai) omitido(s)", ha="right", fontsize=8, color=TEXT_SECONDARY)

    fig.tight_layout()
    return _save(fig, path, show)
