from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True, slots=True)
class Item:

	peso: int
	valor: int


@dataclass(frozen=True, slots=True)
class ResultadoMochilaGulosa:

	valor_total: int
	peso_total: int
	capacidade_restante: int
	itens_selecionados: list[Item]
	quantidade_itens: int


def _validar_entrada(itens: Sequence[Item], capacidade: int) -> None:

	if not isinstance(capacidade, int):
		raise TypeError("A capacidade deve ser um inteiro.")
	if capacidade < 0:
		raise ValueError("A capacidade nao pode ser negativa.")

	for indice, item in enumerate(itens):
		if not isinstance(item.peso, int) or not isinstance(item.valor, int):
			raise TypeError(
				f"Item na posicao {indice} possui peso/valor nao inteiro."
			)
		if item.peso <= 0:
			raise ValueError(
				f"Item na posicao {indice} possui peso nao positivo: {item.peso}."
			)
		if item.valor < 0:
			raise ValueError(
				f"Item na posicao {indice} possui valor negativo: {item.valor}."
			)


def _calcular_razao_valor_peso(item: Item) -> float:

	return item.valor / item.peso


def _ordenar_por_razao(itens: Sequence[Item]) -> list[Item]:

	return sorted(
		itens,
		key=lambda item: (_calcular_razao_valor_peso(item), item.valor, -item.peso),
		reverse=True,
	)


def _selecionar_itens_gulosamente(
	itens_ordenados: Sequence[Item], capacidade: int
) -> list[Item]:

	capacidade_restante = capacidade
	selecionados: list[Item] = []

	for item in itens_ordenados:
		if item.peso <= capacidade_restante:
			selecionados.append(item)
			capacidade_restante -= item.peso

	return selecionados


def resolver_mochila_gulosa(
	itens: Sequence[Item], capacidade: int
) -> ResultadoMochilaGulosa:
	_validar_entrada(itens, capacidade)

	if capacidade == 0 or not itens:
		return ResultadoMochilaGulosa(
			valor_total=0,
			peso_total=0,
			capacidade_restante=capacidade,
			itens_selecionados=[],
			quantidade_itens=0,
		)

	itens_ordenados = _ordenar_por_razao(itens)
	itens_selecionados = _selecionar_itens_gulosamente(itens_ordenados, capacidade)

	peso_total = sum(item.peso for item in itens_selecionados)
	valor_total = sum(item.valor for item in itens_selecionados)
	capacidade_restante = capacidade - peso_total

	return ResultadoMochilaGulosa(
		valor_total=valor_total,
		peso_total=peso_total,
		capacidade_restante=capacidade_restante,
		itens_selecionados=itens_selecionados,
		quantidade_itens=len(itens_selecionados),
	)
