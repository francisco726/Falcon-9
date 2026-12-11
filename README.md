# Simulação de Ascensão do Falcon 9

## Descrição
Este projeto foi desenvolvido no âmbito da Unidade Curricular de **Introdução à Mecânica de Voo, Orbital e Sistemas de Propulsão** e tem como objetivo simular a ascensão do primeiro estágio do lançador **SpaceX Falcon 9 Block 5**, desde a descolagem até ao *Main Engine Cut-Off* (MECO).

A simulação recorre a um modelo físico e numérico do veículo, considerando a interação com a atmosfera e as forças que atuam sobre o lançador durante a ascensão.

Como extensão, pretende-se desenvolver um modelo simplificado de recuperação e aterragem do primeiro estágio.

## Objetivos
- Simular a ascensão do primeiro estágio desde a descolagem até ao MECO.
- Modelar a variação da massa do veículo devido ao consumo de propelente.
- Considerar as forças gravítica, aerodinâmica e propulsiva.
- Modelar as propriedades atmosféricas em função da altitude.
- Analisar os principais parâmetros da trajetória e do voo.
- Desenvolver uma simulação simplificada da recuperação e aterragem do primeiro estágio.

## Modelos Físicos
O modelo de simulação contempla os seguintes componentes:

- **Atmosfera:** Temperatura, pressão, densidade e velocidade do som em função da altitude.
- **Gravidade:** Variação da aceleração gravítica com a altitude.
- **Aerodinâmica:** Resistência aerodinâmica em função das condições atmosféricas e do número de Mach.
- **Propulsão:** Impulso dos motores, influência da pressão atmosférica e consumo de propelente.
- **Dinâmica do veículo:** Integração numérica das equações do movimento.

## Veículo
**SpaceX Falcon 9 Block 5 — Primeiro Estágio**

O primeiro estágio é modelado com nove motores Merlin 1D, utilizando parâmetros do veículo e do sistema propulsivo obtidos a partir de dados publicamente disponíveis e de aproximações de engenharia.

## Tecnologias Utilizadas
- Python
- NumPy, SciPy, pandas
- Matplotlib
- PySide6 (interface gráfica, opcional)

## Como correr
Sempre a partir da raiz do projeto:

```bash
pip install -r requirements.txt          # só a simulação e os testes
pip install -r requirements-gui.txt      # inclui a interface gráfica (PySide6)

python main.py                           # interface gráfica
python main.py --cli                     # análise em linha de comandos + gráficos
python main.py --cli --no-show           # idem, só grava os PNG em results/
pytest                                   # testes
```

## Estrutura do Projeto
```
main.py            ponto de entrada (GUI por defeito, --cli para a análise em texto)
cli.py             análise em linha de comandos: métricas, comparação, sensibilidades, gráficos
config/mission.py  massas (INPUT), programa de voo e valores reais a comparar
data/              dados do Falcon 9 e atmosfera 1976 (CSV)
models/            State, Engine, Vehicle, MassBudget
physics/           atmosfera, gravidade, aerodinâmica, dinâmica (equações do movimento), nozzle (escoamento na tubeira)
simulation/        ascent (guiagem), events (MECO), integrator (solve_ivp), recovery (por fazer)
analysis/          metrics (Max Q, G máx, Δv), validation (dados reais), plots (matplotlib)
gui/               runner (ponte para o solver, sem Qt), main_window e engine_view (corte do motor), em PySide6
tests/             testes da física, da simulação, da tubeira e da GUI
TODO.md            o que falta fazer, por prioridade
```

O código está organizado em módulos, separando a configuração do veículo, os modelos físicos, a dinâmica e a lógica de simulação, de forma a promover a modularidade e facilitar futuras extensões.

## Modelo da subida
- Plano vertical 2D, Terra plana, sem rotação da Terra nem vento.
- Tração T = estrangulamento · T_vácuo − p · A_e; caudal fixo por motor (Isp no vácuo).
- Arrasto com Cd(Mach) interpolado de uma tabela; atmosfera 1976 (log-interpolação de p e ρ).
- Guiagem: subida vertical, *pitch kick*, transição para *gravity turn* (tração alinhada com a velocidade).
- A massa à descolagem e o propelente queimado são **inputs** (`MassBudget`); o MECO dispara quando a massa chega à massa de burnout.
- Balanço de Δv: ideal (vácuo) − pressão ambiente − gravidade − arrasto − direção = velocidade final.

## Motor e tubeira (separador Engine)
`physics/nozzle.py` fecha o modelo do `Engine` com o escoamento dentro da tubeira (quasi-1D, isentrópico, gás perfeito):
a partir da tração no vácuo, do caudal e da área de saída calcula a área da garganta, c*, a pressão e a temperatura na
câmara, e os perfis de T, p, ρ, Mach e velocidade. Com o estrangulamento, a pressão e a densidade escalam com a pressão
na câmara; T, Mach e velocidade só dependem da geometria e do gás. A pressão ambiente dá o estado da saída (sub ou
sobre-expandido, risco de descolamento). Hipóteses: γ = 1,2, massa molar 22 g/mol, ε = 16.

## Hipóteses por calibrar (marcadas `ASSUMPTION` em `config/mission.py` e `data/falcon9.py`)
Curva Cd(Mach) (forma genérica, sem fonte), *pitch kick* e tempo de subida vertical, perfil de estrangulamento
perto do Max Q, limite de aceleração, estrangulamento mínimo, reserva de propelente e massa à descolagem.
Devem ser calibradas com a telemetria da missão Starlink escolhida (`RealFlightReference` e `data/real_flight.csv`).

## Nota
Esta simulação tem fins académicos. Baseia-se em informação pública, aproximações e pressupostos de modelação, não pretendendo reproduzir integralmente os modelos proprietários, os sistemas de controlo ou os procedimentos operacionais reais da SpaceX.
