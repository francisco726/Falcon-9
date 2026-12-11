## GUI

Interface PySide6 com tema claro e dois separadores.

**Mission Control** — inputs da simulação (massa à descolagem, propelente queimado, pitch kick, subida vertical,
limite de G, fator de Cd), visualização esquemática 2D da subida, telemetria em tempo de reprodução e eventos
(Liftoff, Max Q, MECO). *Run simulation* corre o solver e reproduz o voo (1×, 2×, 5× ou 10×); *Skip to end* salta
para o MECO; *Reset* repõe os valores por defeito.

**Flight Analysis** — gráficos de altitude, velocidade, Mach, massa e tração, pressão dinâmica e arrasto,
fator de carga e estrangulamento, balanço de Δv, e um resumo em texto (com a comparação com os dados reais,
quando preenchidos). *Export CSV* grava as séries temporais completas.

**Engine** — corte de secção (axissimétrico) de um Merlin 1D colorido por temperatura, pressão, densidade, Mach ou
velocidade, que acompanha a reprodução: estrangulamento, pressão ambiente, estado da pluma (sub ou sobre-expandido,
risco de descolamento) e valores de câmara, garganta e saída. A pluma é um esquema. Modelo em `physics/nozzle.py`.

Instalar e executar (a partir da raiz do projeto):
```bash
pip install -r requirements-gui.txt
python main.py
```

Arquitetura: `gui/runner.py` liga a interface ao solver (sem Qt, testado em `tests/test_gui.py`);
`MainWindow.load_results(data)` recebe o dicionário de resultados que `runner.to_gui_data` produz.
A "Acceleration" mostrada é a aceleração própria (tração + aerodinâmica), a que um acelerómetro mede.
Nenhum valor é inventado: tudo vem da simulação.
