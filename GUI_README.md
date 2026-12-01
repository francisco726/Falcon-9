## GUI (em desenvolvimento)

Interface PySide6 com tema claro, separadores Mission Control e Flight Analysis,
visualização esquemática 2D, cartões de telemetria, gráficos e exportação CSV.

Instalar dependências:
```bash
pip install -r requirements-gui.txt
```

Executar:
```bash
python main.py
```

A simulação de ascensão ainda está por implementar. O botão Run explica esse estado
em vez de inventar resultados. `MainWindow.load_results(data)` é o ponto de integração
para arrays de resultados reais do solver.
