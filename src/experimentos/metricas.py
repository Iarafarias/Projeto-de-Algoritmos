"""Modelos e persistencia de resultados de benchmark.

Este modulo encapsula o formato de registro das execucoes e a exportacao
padronizada para JSON e CSV.
"""

from __future__ import annotations

from dataclasses import asdict
from dataclasses import dataclass
import csv
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class ExecutionRecord:
	"""Registro de uma unica execucao de benchmark."""

	algoritmo: str
	grupo_instancia: str
	arquivo_instancia: str
	identificador_instancia: str
	seed: int
	execucao_id: int
	duracao_segundos: float
	valor_solucao: int | None
	peso_total: int | None
	quantidade_itens_selecionados: int | None
	sucesso: bool
	erro: str | None


def group_by_algorithm(
	records: list[ExecutionRecord],
) -> dict[str, list[ExecutionRecord]]:
	"""Agrupa registros por nome de algoritmo."""

	grouped: dict[str, list[ExecutionRecord]] = {}
	for record in records:
		grouped.setdefault(record.algoritmo, []).append(record)
	return grouped


def export_records_json(records: list[ExecutionRecord], output_file: Path) -> None:
	"""Exporta lista de registros para JSON."""

	output_file.parent.mkdir(parents=True, exist_ok=True)
	payload = [asdict(record) for record in records]
	with output_file.open("w", encoding="utf-8") as file_handle:
		json.dump(payload, file_handle, ensure_ascii=True, indent=2)


def export_records_csv(records: list[ExecutionRecord], output_file: Path) -> None:
	"""Exporta lista de registros para CSV."""

	output_file.parent.mkdir(parents=True, exist_ok=True)
	fieldnames = [
		"algoritmo",
		"grupo_instancia",
		"arquivo_instancia",
		"identificador_instancia",
		"seed",
		"execucao_id",
		"duracao_segundos",
		"valor_solucao",
		"peso_total",
		"quantidade_itens_selecionados",
		"sucesso",
		"erro",
	]
	with output_file.open("w", encoding="utf-8", newline="") as file_handle:
		writer = csv.DictWriter(file_handle, fieldnames=fieldnames)
		writer.writeheader()
		for record in records:
			writer.writerow(asdict(record))


def export_all_results(
	records: list[ExecutionRecord],
	output_root: Path,
) -> dict[str, dict[str, Path]]:
	"""Exporta resultados separados por algoritmo em JSON e CSV.

	Returns:
		Mapa com os caminhos de arquivos gerados por algoritmo.
	"""

	grouped = group_by_algorithm(records)
	exported: dict[str, dict[str, Path]] = {}

	for algorithm_name, algorithm_records in grouped.items():
		algorithm_dir = output_root / algorithm_name
		json_file = algorithm_dir / "execucoes.json"
		csv_file = algorithm_dir / "execucoes.csv"
		export_records_json(algorithm_records, json_file)
		export_records_csv(algorithm_records, csv_file)
		exported[algorithm_name] = {"json": json_file, "csv": csv_file}

	return exported


def summarize_records(records: list[ExecutionRecord]) -> dict[str, Any]:
	"""Gera resumo descritivo sem analise estatistica inferencial."""

	total = len(records)
	failures = sum(1 for record in records if not record.sucesso)
	success = total - failures
	return {
		"total_execucoes": total,
		"execucoes_sucesso": success,
		"execucoes_falha": failures,
	}
