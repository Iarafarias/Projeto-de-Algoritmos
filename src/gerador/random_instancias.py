from __future__ import annotations

from dataclasses import asdict
from dataclasses import dataclass
import json
from pathlib import Path
import random
from typing import Final


SIZE_SPECS: Final[dict[str, int]] = {
	"I1": 100,
	"I2": 500,
	"I3": 1000,
	"I4": 2000,
	"I5": 5000,
}
INSTANCES_PER_SIZE: Final[int] = 5
ITEM_MIN: Final[int] = 1
ITEM_MAX: Final[int] = 100
CAPACITY_FACTOR: Final[int] = 50


@dataclass(frozen=True, slots=True)
class ItemData:

	id: int
	peso: int
	valor: int
	razao_valor_peso: float


@dataclass(frozen=True, slots=True)
class InstanceData:

	identificador: str
	seed: int
	quantidade_itens: int
	capacidade_mochila: int
	itens: list[ItemData]


def _default_seeds() -> dict[str, list[int]]:

	return {
		"I1": [1101, 1102, 1103, 1104, 1105],
		"I2": [2201, 2202, 2203, 2204, 2205],
		"I3": [3301, 3302, 3303, 3304, 3305],
		"I4": [4401, 4402, 4403, 4404, 4405],
		"I5": [5501, 5502, 5503, 5504, 5505],
	}


def _gerar_itens(qtd_itens: int, rng: random.Random) -> list[ItemData]:

	itens: list[ItemData] = []
	for indice in range(1, qtd_itens + 1):
		peso = rng.randint(ITEM_MIN, ITEM_MAX)
		valor = rng.randint(ITEM_MIN, ITEM_MAX)
		itens.append(
			ItemData(
				id=indice,
				peso=peso,
				valor=valor,
				razao_valor_peso=valor / peso,
			)
		)
	return itens


def gerar_instancia_aleatoria(
	*,
	instance_label: str,
	instance_index: int,
	quantidade_itens: int,
	seed: int,
) -> InstanceData:

	rng = random.Random(seed)
	capacidade = CAPACITY_FACTOR * quantidade_itens
	itens = _gerar_itens(quantidade_itens, rng)

	instancia = InstanceData(
		identificador=f"{instance_label}_instance_{instance_index:02d}",
		seed=seed,
		quantidade_itens=quantidade_itens,
		capacidade_mochila=capacidade,
		itens=itens,
	)
	validar_instancia(instancia)
	return instancia


def validar_instancia(instancia: InstanceData) -> None:

	if instancia.quantidade_itens <= 0:
		raise ValueError("A quantidade de itens deve ser positiva.")

	if len(instancia.itens) != instancia.quantidade_itens:
		raise ValueError(
			"Quantidade de itens informada difere da lista de itens gerada."
		)

	capacidade_esperada = CAPACITY_FACTOR * instancia.quantidade_itens
	if instancia.capacidade_mochila != capacidade_esperada:
		raise ValueError(
			"Capacidade invalida: esperado W = 50 * n, "
			f"obtido {instancia.capacidade_mochila}."
		)

	for item in instancia.itens:
		if not (ITEM_MIN <= item.peso <= ITEM_MAX):
			raise ValueError(f"Peso fora do intervalo [1,100]: {item.peso}.")
		if not (ITEM_MIN <= item.valor <= ITEM_MAX):
			raise ValueError(f"Valor fora do intervalo [1,100]: {item.valor}.")
		if item.id <= 0:
			raise ValueError(f"ID de item invalido: {item.id}.")


def _serializar_instancia(instancia: InstanceData, output_file: Path) -> None:
	"""Serializa uma instancia em JSON com codificacao UTF-8."""

	output_file.parent.mkdir(parents=True, exist_ok=True)
	with output_file.open("w", encoding="utf-8") as file_handle:
		json.dump(asdict(instancia), file_handle, ensure_ascii=True, indent=2)


def gerar_todas_instancias_aleatorias(
	output_root: Path | None = None,
	seeds_map: dict[str, list[int]] | None = None,
) -> list[InstanceData]:

	resolved_root = output_root or Path("src/dados/instancias")
	resolved_seeds = seeds_map or _default_seeds()

	instancias: list[InstanceData] = []
	manifest: dict[str, object] = {
		"intervalo_peso": [ITEM_MIN, ITEM_MAX],
		"intervalo_valor": [ITEM_MIN, ITEM_MAX],
		"fator_capacidade": CAPACITY_FACTOR,
		"instancias_por_tamanho": INSTANCES_PER_SIZE,
		"grupos": {},
	}

	for group_label, quantidade_itens in SIZE_SPECS.items():
		seeds = resolved_seeds.get(group_label)
		if seeds is None:
			raise ValueError(f"Seeds ausentes para o grupo {group_label}.")
		if len(seeds) != INSTANCES_PER_SIZE:
			raise ValueError(
				f"Grupo {group_label} deve possuir {INSTANCES_PER_SIZE} seeds."
			)

		group_dir = resolved_root / group_label
		group_dir.mkdir(parents=True, exist_ok=True)
		manifest["grupos"][group_label] = {
			"quantidade_itens": quantidade_itens,
			"seeds": seeds,
		}

		for instance_index, seed in enumerate(seeds, start=1):
			instancia = gerar_instancia_aleatoria(
				instance_label=group_label,
				instance_index=instance_index,
				quantidade_itens=quantidade_itens,
				seed=seed,
			)
			instance_file = group_dir / f"instance_{instance_index:02d}.json"
			_serializar_instancia(instancia, instance_file)
			instancias.append(instancia)

	manifest_path = resolved_root / "manifesto_instancias.json"
	with manifest_path.open("w", encoding="utf-8") as file_handle:
		json.dump(manifest, file_handle, ensure_ascii=True, indent=2)

	return instancias


if __name__ == "__main__":
	gerar_todas_instancias_aleatorias()
