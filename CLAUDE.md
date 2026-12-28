# Instruções para o Claude Code

O GeoAnalyzer calcula quanto cada classe de um mapa ocupa dentro de uma área. O método está em
`docs/METHODOLOGY.md` e as decisões em `docs/DECISIONS.md`. Leia os dois antes de propor mudanças.

## Regras do cálculo
- Não meça área em graus nem em Web Mercator.
- Arquivo com CRS desconhecido é recusado. Não atribua um CRS por suposição.
- Una a área antes de recortar e trate as sobreposições entre classes.
- Zero, campo sem classe e falta de cobertura são coisas diferentes e aparecem separadas.
- Não arredonde no meio do cálculo.
- Registre dados, versões, método, CRS e avisos em cada resultado.
- O cálculo não depende da tela, e a tela funciona sem internet.

## Dados
- Não invente dados, fontes, critérios ambientais ou resultados.
- Não baixe dados sem autorização.
- Dados de teste inventados precisam estar identificados.

## Trabalho
1. Antes de editar, apresente o plano, os arquivos e os riscos.
2. Faça uma etapa por vez e espere a aprovação.
3. Rode os testes e mostre o resultado antes de dizer que funcionou.
4. Ao achar um erro, corrija a causa.
5. Não apague arquivos nem envie commits sem autorização.
6. Escreva em português simples e direto.
