"""Infraestrutura de benchmark para Mochila 0-1.

Este modulo executa Programacao Dinamica e algoritmo Guloso sobre as mesmas
instancias, com warm-up, 10 repeticoes por algoritmo/instancia e exportacao
padronizada de resultados.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sys
import time
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))

from src.algoritmos.algo_guloso import Item as GreedyItem
from src.algoritmos.algo_guloso import resolver_mochila_gulosa
from src.algoritmos.prog_dinam import Item as DynamicItem
from src.algoritmos.prog_dinam import resolver_mochila_prog_dinamica
from src.experimentos.metricas import ExecutionRecord
from src.experimentos.metricas import export_all_results
from src.experimentos.metricas import summarize_records


REPETITIONS = 10
INSTANCE_SIZES: dict[str, int] = {
	"I1": 100,
	"I2": 500,
	"I3": 1000,
	"I4": 2000,
	"I5": 5000,
}
INSTANCES_PER_GROUP = 5


@dataclass(frozen=True, slots=True)
class BenchmarkContext:
	"""Contexto unico de benchmark para garantir ambiente consistente."""

	instances_root: Path
	results_root: Path
	python_version: str
	perf_counter_name: str


@dataclass(frozen=True, slots=True)
class LoadedInstance:
	"""Representa instancia carregada do disco para benchmark."""

	group: str
	file_name: str
	identifier: str
	seed: int
	capacity: int
	items: list[dict[str, int]]


def _build_context() -> BenchmarkContext:
	"""Cria contexto de execucao e caminhos padrao."""

	return BenchmarkContext(
		instances_root=Path("src/dados/instancias"),
		results_root=Path("src/dados/resultados/benchmark"),
		python_version=sys.version.split()[0],
		perf_counter_name=time.perf_counter.__name__,
	)


def _assert_prerequisites(context: BenchmarkContext) -> None:
	"""Valida pre-condicoes obrigatorias antes do benchmark oficial."""

	if not context.instances_root.exists():
		raise RuntimeError("Diretorio de instancias nao encontrado.")

	missing_groups = [
		group for group in INSTANCE_SIZES if not (context.instances_root / group).exists()
	]
	if missing_groups:
		raise RuntimeError(f"Grupos de instancia ausentes: {missing_groups}")

	# Verifica disponibilidade dos algoritmos sem alterar seus codigos.
	if not callable(resolver_mochila_prog_dinamica):
		raise RuntimeError("Programacao Dinamica indisponivel.")
	if not callable(resolver_mochila_gulosa):
		raise RuntimeError("Algoritmo Guloso indisponivel.")


def _instance_paths(context: BenchmarkContext) -> list[tuple[str, Path]]:
	"""Lista todos os arquivos esperados de instancia."""

	paths: list[tuple[str, Path]] = []
	for group in INSTANCE_SIZES:
		for index in range(1, INSTANCES_PER_GROUP + 1):
			paths.append(
				(group, context.instances_root / group / f"instance_{index:02d}.json")
			)
	return paths


def _load_instance(group: str, path: Path) -> LoadedInstance:
	"""Carrega instancia JSON e converte para estrutura interna."""

	with path.open("r", encoding="utf-8") as file_handle:
		payload = json.load(file_handle)

	identifier = str(payload["identificador"])
	seed = int(payload["seed"])
	capacity = int(payload["capacidade_mochila"])
	items_payload = payload["itens"]

	items: list[dict[str, int]] = []
	for item in items_payload:
		items.append(
			{
				"id": int(item["id"]),
				"peso": int(item["peso"]),
				"valor": int(item["valor"]),
			}
		)

	return LoadedInstance(
		group=group,
		file_name=path.name,
		identifier=identifier,
		seed=seed,
		capacity=capacity,
		items=items,
	)


def _to_dynamic_items(items: list[dict[str, int]]) -> list[DynamicItem]:
	"""Converte itens carregados para o tipo do algoritmo de PD."""

	return [DynamicItem(peso=item["peso"], valor=item["valor"]) for item in items]


def _to_greedy_items(items: list[dict[str, int]]) -> list[GreedyItem]:
	"""Converte itens carregados para o tipo do algoritmo Guloso."""

	return [GreedyItem(peso=item["peso"], valor=item["valor"]) for item in items]


def _run_dynamic(instance: LoadedInstance) -> tuple[int, int, int]:
	"""Executa Programacao Dinamica em uma instancia."""

	result = resolver_mochila_prog_dinamica(
		_to_dynamic_items(instance.items),
		instance.capacity,
	)
	return (
		int(result.valor_otimo),
		int(result.peso_total),
		int(len(result.itens_selecionados)),
	)


def _run_greedy(instance: LoadedInstance) -> tuple[int, int, int]:
	"""Executa heuristica Gulosa em uma instancia."""

	result = resolver_mochila_gulosa(
		_to_greedy_items(instance.items),
		instance.capacity,
	)
	return (
		int(result.valor_total),
		int(result.peso_total),
		int(result.quantidade_itens),
	)


def _measure_execution(
	algorithm_name: str,
	instance: LoadedInstance,
	run_id: int,
) -> ExecutionRecord:
	"""Mede uma execucao unica com time.perf_counter()."""

	started = time.perf_counter()
	try:
		if algorithm_name == "dynamic_programming":
			solution_value, total_weight, selected_count = _run_dynamic(instance)
		elif algorithm_name == "greedy":
			solution_value, total_weight, selected_count = _run_greedy(instance)
		else:
			raise ValueError(f"Algoritmo desconhecido: {algorithm_name}")

		duration = time.perf_counter() - started
		return ExecutionRecord(
			algoritmo=algorithm_name,
			grupo_instancia=instance.group,
			arquivo_instancia=instance.file_name,
			identificador_instancia=instance.identifier,
			seed=instance.seed,
			execucao_id=run_id,
			duracao_segundos=duration,
			valor_solucao=solution_value,
			peso_total=total_weight,
			quantidade_itens_selecionados=selected_count,
			sucesso=True,
			erro=None,
		)
	except Exception as exc:  # noqa: BLE001
		duration = time.perf_counter() - started
		return ExecutionRecord(
			algoritmo=algorithm_name,
			grupo_instancia=instance.group,
			arquivo_instancia=instance.file_name,
			identificador_instancia=instance.identifier,
			seed=instance.seed,
			execucao_id=run_id,
			duracao_segundos=duration,
			valor_solucao=None,
			peso_total=None,
			quantidade_itens_selecionados=None,
			sucesso=False,
			erro=f"{type(exc).__name__}: {exc}",
		)


def _warmup(instances: list[LoadedInstance]) -> None:
	"""Executa rodada de aquecimento sem registrar tempo.

	O warm-up reduz interferencias de primeira execucao, como carregamento de
	modulos, inicializacao interna de objetos e estabilizacao de caches.
	"""

	if not instances:
		return
	first = instances[0]
	_run_dynamic(first)
	_run_greedy(first)


def _validate_postconditions(records: list[ExecutionRecord]) -> list[str]:
	"""Valida cobertura e cardinalidade exigidas pelo edital."""

	errors: list[str] = []
	expected_instances = {
		(group, f"instance_{index:02d}.json")
		for group in INSTANCE_SIZES
		for index in range(1, INSTANCES_PER_GROUP + 1)
	}
	for algorithm in ("dynamic_programming", "greedy"):
		for group, file_name in expected_instances:
			count = sum(
				1
				for record in records
				if record.algoritmo == algorithm
				and record.grupo_instancia == group
				and record.arquivo_instancia == file_name
			)
			if count != REPETITIONS:
				errors.append(
					"Cardinalidade invalida: "
					f"{algorithm} em {group}/{file_name} possui {count} "
					f"execucoes, esperado {REPETITIONS}."
				)
	return errors


def run_benchmark_official() -> dict[str, Any]:
	"""Executa benchmark oficial completo e exporta resultados."""

	context = _build_context()
	_assert_prerequisites(context)

	paths = _instance_paths(context)
	instances = [_load_instance(group, path) for group, path in paths]

	_warmup(instances)

	records: list[ExecutionRecord] = []
	for instance in instances:
		for algorithm_name in ("dynamic_programming", "greedy"):
			for run_id in range(1, REPETITIONS + 1):
				record = _measure_execution(algorithm_name, instance, run_id)
				records.append(record)

	exported_files = export_all_results(records, context.results_root)
	summary = summarize_records(records)
	validation_errors = _validate_postconditions(records)

	manifest = {
		"python_version": context.python_version,
		"timer": context.perf_counter_name,
		"repeticoes": REPETITIONS,
		"instancias_por_grupo": INSTANCES_PER_GROUP,
		"grupos": INSTANCE_SIZES,
		"summary": summary,
		"post_validation_errors": validation_errors,
		"exports": {
			key: {fmt: str(path) for fmt, path in paths_map.items()}
			for key, paths_map in exported_files.items()
		},
	}

	manifest_path = context.results_root / "manifesto_benchmark.json"
	manifest_path.parent.mkdir(parents=True, exist_ok=True)
	with manifest_path.open("w", encoding="utf-8") as file_handle:
		json.dump(manifest, file_handle, ensure_ascii=True, indent=2)

	return {
		"manifest_path": str(manifest_path),
		"summary": summary,
		"post_validation_errors": validation_errors,
	}


def main() -> int:
	"""Ponto de entrada CLI do benchmark oficial."""

	result = run_benchmark_official()
	print(json.dumps(result, ensure_ascii=True, indent=2))
	return 0 if not result["post_validation_errors"] else 1


if __name__ == "__main__":
	raise SystemExit(main())
