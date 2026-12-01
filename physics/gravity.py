# ==========================================
# GRAVITY - GENERAL PROPERTIES
# ==========================================

MU_EARTH = 3.986004418e14                  # m^3/s^2 (G*M; mais preciso do que G e M separados)
EARTH_RADIUS = 6371000.0                   # m

# Gravidade padrão: constante por definição, usada na definição de Isp (Isp = F / (mdot * g0)).
# NÃO é a gravidade à superfície do modelo (essa calcula-se com get_gravitic_acceleration(0)).
STANDARD_GRAVITY = 9.80665                  # m/s^2


# ==========================================
# GRAVITIC PROPERTIES
# ==========================================

def get_gravitic_acceleration(height):
    """Gravidade local g(h) [m/s^2] à altitude geométrica 'height' [m]."""
    radius = EARTH_RADIUS + height
    if radius <= 0:
        raise ValueError("Radius from Earth's center must be positive.")
    return MU_EARTH / radius**2
