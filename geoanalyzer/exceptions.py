"""Erros que o GeoAnalyzer mostra ao usuário. A mensagem diz o que houve e o que corrigir."""


class GeoAnalyzerError(Exception):
    """Base de todos os erros do pacote. Capturar esta classe pega qualquer um deles."""


class ReadError(GeoAnalyzerError):
    """O arquivo não existe, passou do limite ou não é um GeoJSON que dê para ler."""


class CrsError(GeoAnalyzerError):
    """O CRS é desconhecido ou não combina com as coordenadas."""


class ValidationError(GeoAnalyzerError):
    """O arquivo abriu, mas o conteúdo não serve para a análise."""


class CalculationError(GeoAnalyzerError):
    """As áreas calculadas não fecham entre si. O resultado não pode ser usado."""


class ExportError(GeoAnalyzerError):
    """O resultado não pôde ser gravado."""
