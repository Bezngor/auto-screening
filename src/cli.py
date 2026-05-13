"""CLI entry point for auto-screening."""
import click

from src.parsers.rusprofile import RusprofileParser
from src.scorer.engine import ScoringEngine
from src.exporters.yougile import YougileExporter


@click.group()
def cli() -> None:
    """Auto-Screening CLI — FactoryAll."""
    pass


@cli.command()
@click.option("--industry", required=True, help="Отрасль (например, 'металлообработка')")
@click.option("--region", default="", help="Регион (например, 'Белгородская область')")
@click.option("--output", default="csv", type=click.Choice(["csv", "json", "yougile"]), help="Куда выгрузить результаты")
@click.option("--threshold", default=50, help="Порог PASS (по умолчанию 50)")
def screen(industry: str, region: str, output: str, threshold: int) -> None:
    """Запустить скрининг по отрасли и региону."""
    click.echo(f"=== Auto-Screening: {industry} | {region} ===")
    click.echo(f"Порог: {threshold}")

    # TODO: implement full pipeline
    # 1. Search Rusprofile
    # 2. Score each company
    # 3. Filter by threshold
    # 4. Export
    click.echo("[STUB] Пока парсеры не реализованы.")


@cli.command()
@click.option("--source", type=click.Choice(["rusprofile", "hhru"]), required=True)
@click.option("--query", default="", help="Поисковый запрос (название или ИНН)")
def test(source: str, query: str) -> None:
    """Тестировать один источник на конкретной компании."""
    click.echo(f"=== Тест {source}: {query} ===")

    if source == "rusprofile":
        parser = RusprofileParser()
        result = parser.fetch_by_inn(query)
        click.echo(result.model_dump_json(indent=2))

    # TODO: hhru test


@cli.command()
@click.option("--source", type=click.Choice(["hhru"]), required=True)
def auth(source: str) -> None:
    """Аутентификация в источнике (OAuth и т.д.)."""
    click.echo(f"=== Auth {source} ===")
    click.echo("[STUB] OAuth flow not implemented yet.")


if __name__ == "__main__":
    cli()
