import numpy as np
import pandas as pd
from pathlib import Path


# ==========================================
# ATMOSPHERE - GENERAL PROPERTIES
# ==========================================

gamma = 1.4                                # Pode-se aproximar o ar a um gás diatómico

R_bar_air = 8.31432                        # J/(mol K)
M_air = 0.0289644                          # kg/mol
R_air = R_bar_air / M_air                  # J/(kg K)


# ==========================================
# ATMOSPHERIC DATA
# ==========================================

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "Standard_Atmosphere_1976.csv"
data = pd.read_csv(DATA_PATH)

altitudes = data["Z_m"].to_numpy(dtype=np.float64)
temperatures = data["T_K"].to_numpy(dtype=np.float64)
pressures = data["P_mb"].to_numpy(dtype=np.float64) * 100.0     # Já convertido para Pa
densities = data["rho_kg_m3"].to_numpy(dtype=np.float64)

# A pressão e a densidade decaem de forma aproximadamente exponencial,
# logo o seu logaritmo é aproximadamente linear e interpola-se melhor
log_pressures = np.log(pressures)                               # logaritmo natural da coluna das pressões
log_densities = np.log(densities)                               # logaritmo natural da coluna das densidades

# ==========================================
# ATMOSPHERIC PROPERTIES (np.interp)
# ==========================================

def get_air_temperature(height):
    return float(np.interp(height, altitudes, temperatures))    # K

def get_air_pressure(height):
    if height > altitudes[-1]:                                  # se ultrapassar a altitude máxima do .csv, dá return 0
        return 0.0
    return float(np.exp(np.interp(height, altitudes, log_pressures)))

def get_air_density(height):
    if height > altitudes[-1]:                                  # se ultrapassar a altitude máxima do .csv, dá return 0
        return 0.0
    return float(np.exp(np.interp(height, altitudes, log_densities)))

def get_speed_of_sound(height):
    T = np.interp(height, altitudes, temperatures)
    return float((gamma * R_air * T) ** 0.5)                    # m/s

def get_Mach(height, velocity):
    return abs(velocity / get_speed_of_sound(height))           # previne Mach negativo na descida

def get_atmosphere(height):
    T = get_air_temperature(height)
    P = get_air_pressure(height)
    rho = get_air_density(height)
    a = (gamma * R_air * T) ** 0.5
    return T, P, rho, a


# ==========================================
# ATMOSPHERE - PROPERTIES AT SEA LEVEL
# ==========================================

T0 = get_air_temperature(height=0)         # K
p0 = get_air_pressure(height=0)            # Pa
rho0 = get_air_density(height=0)           # kg/m^3
