from __future__ import annotations

from dataclasses import asdict
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ManualItem:
	id: int
	peso: int
	valor: int


@dataclass(frozen=True, slots=True)
class ManualAdversarialInstance:

	identificador: str
	descricao: str
	capacidade_mochila: int
	itens: list[ManualItem]


def validar_instancia_adversarial(instancia: ManualAdversarialInstance) -> None:

	if not instancia.identificador.strip():
		raise ValueError("Identificador da instancia adversarial nao pode ser vazio.")
	if not instancia.descricao.strip():
		raise ValueError("Descricao da instancia adversarial nao pode ser vazia.")
	if instancia.capacidade_mochila <= 0:
		raise ValueError("Capacidade da mochila deve ser positiva.")
	if not instancia.itens:
		raise ValueError("A instancia adversarial deve conter ao menos um item.")

	ids_vistos: set[int] = set()
	for item in instancia.itens:
		if item.id <= 0:
			raise ValueError(f"ID de item invalido: {item.id}.")
		if item.id in ids_vistos:
			raise ValueError(f"ID de item duplicado: {item.id}.")
		if item.peso <= 0:
			raise ValueError(f"Peso invalido para item {item.id}: {item.peso}.")
		if item.valor <= 0:
			raise ValueError(f"Valor invalido para item {item.id}: {item.valor}.")
		ids_vistos.add(item.id)


def serializar_instancia_adversarial(
	instancia: ManualAdversarialInstance,
	output_root: Path | None = None,
) -> Path:

	validar_instancia_adversarial(instancia)

	resolved_root = output_root or Path("src/dados/instancias/adversariais")
	resolved_root.mkdir(parents=True, exist_ok=True)

	payload = asdict(instancia)
	for item in payload["itens"]:
		item["razao_valor_peso"] = item["valor"] / item["peso"]

	output_file = resolved_root / f"{instancia.identificador}.json"
	with output_file.open("w", encoding="utf-8") as file_handle:
		json.dump(payload, file_handle, ensure_ascii=True, indent=2)

	return output_file
