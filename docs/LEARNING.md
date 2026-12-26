# Anotações de estudo

## Fase 0

**Ambiente virtual.** A pasta `.venv` guarda as bibliotecas deste projeto, separadas do resto do
computador. Se der problema, apague a pasta e instale de novo.

**Fixture.** É um dado pequeno, feito para teste, com resposta conhecida. Um quadrado de 1.000 m
por 1.000 m tem 1.000.000 m², ou 100 hectares. Se o programa der outro número, o erro é dele.

**CRS.** Diz a que lugar da Terra cada coordenada corresponde. O GeoJSON guarda graus, e não dá
para medir área em graus. Por isso os testes passam tudo para metros com `to_crs(31983)` antes de
usar `.area`.

**União e soma.** Duas áreas de 100 ha com 50 ha em comum somam 200, mas ocupam 150. A união conta
o pedaço em comum uma vez só.

### Exercício (uns 20 minutos)

1. Em `tests/fixtures/esperado.json`, mude a vegetação de `tema_disjunto` de 40 para 41. Rode os
   testes, leia o erro e desfaça.
2. Em `gerar.py`, crie `tema_faixa` com uma classe que vai de 0 a 250 m. Calcule os hectares no
   papel.
3. Rode `python tests/fixtures/gerar.py`, copie sua resposta para `esperado.json` e rode os testes
   de novo. O caso novo entra sozinho.

Resposta do item 2: 250 × 1.000 = 250.000 m², ou 25 ha. Sobram 75 ha sem cobertura.
