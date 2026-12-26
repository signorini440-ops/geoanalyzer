# Aprendizado

## Fase 0

**Ambiente virtual.** A pasta `.venv` guarda as bibliotecas só deste projeto. Se algo quebrar,
apague a pasta e instale de novo.

**Fixture.** Um dado pequeno, criado para teste, com resposta conhecida. Exemplo: um quadrado de
1.000 m × 1.000 m tem 1.000.000 m², ou 100 hectares. Se o programa disser outra coisa, ele errou.

**CRS.** É a regra que liga números a lugares. O GeoJSON guarda graus, e grau não mede área. Por
isso os testes convertem para metros com `to_crs(31983)` antes de usar `.area`.

**União e soma.** Duas áreas de 100 ha que se cruzam em 50 ha somam 200, mas ocupam 150. A união
conta o pedaço comum uma vez só.

### Exercício (cerca de 20 minutos)

1. Em `tests/fixtures/esperado.json`, troque a vegetação de `tema_disjunto` de 40 para 41.
   Rode os testes, leia a mensagem de erro e desfaça.
2. Em `gerar.py`, crie `tema_faixa`: uma classe de 0 a 250 m. Calcule os hectares no papel.
3. Rode `python tests/fixtures/gerar.py`, escreva o resultado do papel em `esperado.json` e
   rode os testes. O novo caso entra sozinho.

Resposta do item 2: 250 × 1.000 = 250.000 m² = 25 ha; sem cobertura, 75 ha.
