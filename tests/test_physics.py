from physics import (atmosphere,
                     gravity,
                     aerodynamics,
                     dynamics)


altura = float(input("Escreve a altura: "))
velocidade = float(input("Escreve a tua velocidade: "))
print (f"Altura: {altura} m\n"
       f"Temperatura: {atmosphere.get_air_temperature(altura)} K\n"
       f"Densidade: {atmosphere.get_air_density(altura)} kg/m3\n"
       f"Pressão: {atmosphere.get_air_pressure(altura)} Pa\n"
       f"Velocidade do som: {atmosphere.get_speed_of_sound(altura)} m/s\n"
       f"Mach: {atmosphere.get_Mach(altura, velocidade)}") 
