"""Eventos de paragem do integrador (funções passadas ao solve_ivp em 'events').

Convenção do solve_ivp: o evento dispara quando a função muda de sinal; 'terminal' pára a integração.
O estado é o array [x, y, vx, vy, massa] (ver models/state.py).
"""

MASS_INDEX = 4
ALTITUDE_INDEX = 1


def make_meco_event(burnout_mass):
    """MECO: a massa desce até à massa de burnout (= massa inicial - propelente queimado)."""

    def meco(t, y):
        return y[MASS_INDEX] - burnout_mass

    meco.terminal = True
    meco.direction = -1
    return meco


def make_ground_event(tolerance=1.0):
    """Segurança: pára se o veículo afundar 'tolerance' metros abaixo do solo (T/W < 1)."""

    def ground(t, y):
        return y[ALTITUDE_INDEX] + tolerance

    ground.terminal = True
    ground.direction = -1
    return ground


# Max Q e G máximo não são eventos de paragem: calculam-se depois da integração, sobre o resultado (analysis/metrics.py).
