# O que falta fazer

Enunciado (Falcon 9, tema 8d): **(i)** revisão bibliográfica do sistema propulsivo e recolha de dados;
**(ii)** análise teórica simplificada com comparação com dados reais: subida do 1.º andar até ao burnout,
com **pressão dinâmica máxima (Max Q)** e **G máximo**, e **reentrada/regresso do booster**.
Relatório: máximo de 20 páginas.

Legenda: `[x]` feito · `[ ]` por fazer · **P1** obrigatório para cumprir o enunciado · **P2** importante · **P3** opcional

---

## Já feito

- [x] Física: atmosfera 1976 (com log-interpolação), gravidade, aerodinâmica, dinâmica 2D
- [x] Modelos: `State`, `Engine` (T = T_vác − p·A_e), `Vehicle` com Cd(Mach), `MassBudget` (a massa é input)
- [x] Subida até ao MECO: guiagem (vertical, pitch kick, gravity turn), estrangulamento, limite de G, integrador, evento de MECO
- [x] Métricas: Max Q, G máximo, MECO, balanço de Δv (ideal − pressão − gravidade − arrasto − direção)
- [x] Análise de sensibilidade (Cd, pitch kick, limite de G) e gráficos (`python main.py --cli`)
- [x] GUI: inputs, reprodução, telemetria, gráficos, resumo, exportação CSV
- [x] Separador **Engine**: corte de secção da tubeira (T, p, ρ, Mach, velocidade) que acompanha a simulação
- [x] Testes (`pytest`): física, simulação, tubeira e GUI

---

## 1. Dados reais e calibração (P1: sem isto não há "comparação com dados reais")

- [ ] **Confirmar com o docente:** o Falcon 9 já foi escolhido por outro grupo? Python é aceite? Data de entrega, formato (relatório + código) e se há defesa
- [ ] **Escolher a missão Starlink** (n.º do voo, data, booster, massa da carga) e registar a fonte
- [ ] Recolher da transmissão ou do press kit: instante e valores de **Max Q** e **MECO** (altitude, velocidade), separação, e saber se a velocidade mostrada é relativa à Terra ou inercial
- [ ] Preencher `RealFlightReference` em `config/mission.py` e, se possível, `data/real_flight.csv` (colunas `t_s, altitude_km, speed_kmh`)
- [ ] **Massa à descolagem real** (1.º andar + 2.º andar + carenagem + carga) e reserva de propelente → `LIFTOFF_MASS` e `PROPELLANT_RESERVE`
- [ ] **Confirmar os dados do Merlin 1D com fonte:** tração no nível do mar e no vácuo, Isp, razão de expansão (assumi 16), pressão na câmara (o modelo dá ≈ 12 MPa; o valor publicado é ≈ 9,7 MPa, e a diferença vem de ε e do gás equivalente), n.º de motores ligados no MECO
- [ ] **Calibrar os parâmetros livres** com a telemetria: fator de Cd, pitch kick, tempo de subida vertical, perfil de estrangulamento, limite de G. Sugestão: `analysis/calibration.py` com `scipy.optimize.least_squares`
- [ ] Fundamentar a curva **Cd(Mach)** (referência, RASAero ou justificá-la como calibrada) e registar a área de referência usada (carenagem, 21,2 m²)
- [ ] Tudo o que está marcado `ASSUMPTION` no código passa a ter valor com fonte, ou fica justificado no relatório

## 2. Regresso do booster (P1: o enunciado pede "booster re-entry/return")

- [ ] Decidir o âmbito: só queda balística + entry burn + landing burn, ou também boostback? Drone ship ou RTLS? (sugestão: o mais simples que ainda seja interessante)
- [ ] `simulation/recovery.py` (hoje só tem um docstring): separação e fase balística pós-MECO, reentrada, entry burn, landing burn
- [ ] Modelo do booster no regresso: massa seca + propelente de reserva, Cd com as grid fins, 1 ou 3 motores com estrangulamento mínimo (com T/W mínimo > 1 não há *hover*, logo o landing burn é do tipo "suicide burn")
- [ ] Eventos (entry burn, landing burn, touchdown) e métricas (velocidade de aterragem, propelente gasto, G máximo na reentrada, pressão dinâmica)
- [ ] Ligar à GUI (nova fase na reprodução e no separador Engine, com menos motores)
- [ ] Comparar com a transmissão (instantes de entry burn e landing burn)
- [ ] Testes da recuperação

## 3. Melhorias do modelo (P2)

- [ ] Decidir e registar as simplificações: Terra plana (o termo v²/R vale ≈ 9 % de g a ~2,3 km/s), sem rotação da Terra (≈ +400 m/s para leste), sem vento, Cd único, sem efeito da pluma no arrasto de base
- [ ] Programa de *pitch* tabelado, pitch(t), como alternativa ao gravity turn puro: o MECO é muito sensível ao pitch kick (1° → 2° muda a altitude de 90 km para 55 km)
- [ ] Verificar se o Falcon 9 desliga motores antes do MECO e modelar com `engine_schedule`
- [ ] Referencial da velocidade: inercial vs relativo à Terra, consoante o que a transmissão mostra
- [ ] Opcional: curvatura da Terra e rotação (referencial inercial)

## 4. Verificação e validação (P1/P2)

- [ ] Completar `tests/test_physics.py`: atmosfera ao nível do mar, a 11 km e acima do CSV; aerodinâmica (v = 0, arrasto oposto à velocidade); dinâmica (queda livre = −g)
- [ ] Testes de convergência (tolerância, passo máximo) e de coerência com Tsiolkovsky no vácuo
- [ ] **Tabela final simulação vs real** com erros (%) e discussão das diferenças
- [ ] Sensibilidades finais para o relatório (Cd, massa, kick, estrangulamento, limite de G) e a incerteza que daí vem

## 5. Separador Engine (P3)

- [ ] Validar γ, massa molar e ε do gás de escape contra uma fonte (por agora são hipóteses: γ = 1,2; 22 g/mol; ε = 16)
- [ ] A T, o Mach e a velocidade ao longo da tubeira só dependem da geometria; só a pressão e a densidade escalam com o estrangulamento. Para a temperatura variar de facto seria preciso um modelo de combustão (por exemplo NASA CEA, com razão O/F e dissociação)
- [ ] Opcional: fluxo de calor na parede (Bartz), descolamento do escoamento a pressão ambiente alta (hoje só há aviso, não afeta a tração) e os 9 motores lado a lado

## 6. GUI (P3)

- [ ] Pausa e *slider* de tempo na reprodução; sobrepor os dados reais aos gráficos quando houver `real_flight.csv`
- [ ] Mostrar a fase de recuperação
- [ ] Testar no Windows (só foi testada em modo *offscreen*); se for preciso, correr a simulação numa *thread*

## 7. Relatório (máx. 20 páginas) (P1)

- [ ] Estrutura: introdução e contexto → dados do veículo e do motor → modelo e hipóteses → resultados → comparação com dados reais → recuperação → conclusões e limitações → referências
- [ ] **Fase (i)**, revisão bibliográfica: Falcon 9 Block 5, Merlin 1D, missão Starlink escolhida, atmosfera padrão 1976, dados de massa e tração (cada valor com a sua fonte)
- [ ] **Fase (ii)**, análise teórica: equações do movimento, atmosfera, gravidade, arrasto, propulsão e tubeira, Tsiolkovsky e perdas, Max Q e G máximo
- [ ] Figuras e tabelas (de `results/`, geradas por `python main.py --cli`): liftoff, Max Q, MECO e, depois, a aterragem
- [ ] Comparação com os dados reais e discussão honesta das diferenças
- [ ] Limitações e trabalho futuro
- [ ] Referências, revisão final (≤ 20 páginas, unidades, legendas, fontes)

## 8. Código e entrega (P2)

- [ ] README final com instruções e hipóteses; `requirements.txt` com versões
- [ ] Limpar o repositório (`__pycache__`, `results/`), uniformizar a língua dos comentários e o nome dos ficheiros
- [ ] Verificar que corre numa máquina limpa (`pip install -r requirements-gui.txt`, `pytest`, `python main.py`)
- [ ] Preparar a apresentação ou defesa, se existir (perguntar ao docente)

---

## Ordem sugerida

1. Escolher a missão e recolher os dados reais (secção 1), porque desbloqueia a calibração, a validação e o relatório
2. Recuperação do booster (secção 2), porque é metade do enunciado
3. Calibração, tabela de erros e sensibilidades (secções 1 e 4)
4. Relatório em paralelo com os resultados (secção 7)
5. Melhorias do modelo, Engine e GUI (secções 3, 5 e 6) só se sobrar tempo
