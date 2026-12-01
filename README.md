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
- NumPy
- SciPy
- Matplotlib

## Estrutura do Projeto
O código está organizado em módulos, separando a configuração do veículo, os modelos físicos, a dinâmica e a lógica de simulação, de forma a promover a modularidade e facilitar futuras extensões.

## Nota
Esta simulação tem fins académicos. Baseia-se em informação pública, aproximações e pressupostos de modelação, não pretendendo reproduzir integralmente os modelos proprietários, os sistemas de controlo ou os procedimentos operacionais reais da SpaceX.
