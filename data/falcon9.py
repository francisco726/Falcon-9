import math

# ==========================================
# FALCON 9 - GENERAL PROPERTIES
# ==========================================
initial_mass = 549054             # kg (liftoff mass) - valor de referência; a massa é INPUT da simulação (config/mission.py)

diameter = 3.7                    # m
vehicle_length = 69.8             # m

number_of_stages = 2
number_of_engines = 10            # (9+1)

fuel = "RP-1"
oxidizer = "LOX"


# ==========================================
# PAYLOAD CAPACITY
# ==========================================
payload_leo = 22800               # kg
payload_gto = 8300                # kg
payload_mars = 4020               # kg


# ==========================================
# PAYLOAD FAIRING
# ==========================================
fairing_diameter = 5.2            # m
fairing_height = 13.1             # m


# ==========================================
# FIRST STAGE - MERLIN 1D
# ==========================================
number_of_first_stage_engines = 9

first_stage_length = 41.2                                  # m

dry_mass_first_stage = 25600                               # kg
propellant_mass_first_stage = 395700                       # kg

total_mass_first_stage = dry_mass_first_stage + propellant_mass_first_stage


# Engine thrust
thrust_merlin_1d_sea_level = 845.22e3                      # N/engine
thrust_merlin_1d_vacuum = 914.11e3                         # N/engine

first_stage_thrust_sea_level = number_of_first_stage_engines * thrust_merlin_1d_sea_level
first_stage_thrust_vacuum = number_of_first_stage_engines * thrust_merlin_1d_vacuum


# Engine performance
isp_merlin_1d_sea_level = 283                              # s
isp_merlin_1d_vacuum = 312                                 # s

first_stage_burn_time = 162                                # s (nominal)

first_stage_average_mass_flow_rate = propellant_mass_first_stage / first_stage_burn_time # kg/s


# ==========================================
# AERODYNAMIC PROPERTIES
# ==========================================
reference_area = math.pi * fairing_diameter**2 / 4         # m^2 (secção máxima: carenagem)

cd_constant = 0.35                                         # Cd constante (só para comparação)

# Cd(Mach) ILUSTRATIVO: forma típica de um lançador esbelto (estimativa SEM FONTE).
# A forma vem do comportamento geral (subsónico ~constante, pico transónico, descida no supersónico);
# a magnitude (cd_subsonic) é para CALIBRAR com a telemetria. Referido a reference_area.
mach_table = (0.0, 0.5, 0.8, 0.95, 1.05, 1.2, 1.5, 2.0, 3.0, 4.0, 5.0, 8.0)
cd_shape   = (1.00, 1.00, 1.17, 1.60, 2.30, 2.20, 1.90, 1.50, 1.10, 0.90, 0.80, 0.70)
cd_subsonic = 0.30
cd_table = tuple(cd_subsonic * s for s in cd_shape)


# ==========================================
# PHYSICAL CONSTANTS (referência; as usadas no código estão em physics/gravity.py)
# ==========================================
g0 = 9.80665                                               # m/s^2
earth_radius = 6371000                                     # m
earth_mu = 3.986004418e14                                  # m^3/s^2
