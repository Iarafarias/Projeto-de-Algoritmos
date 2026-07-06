from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True, slots=True)
class Item:

	peso: int
	valor: int


@dataclass(frozen=True, slots=True)
class ResultadoMochila:

	valor_otimo: int
	itens_selecionados: list[Item]
	peso_total: int
	valor_total: int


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


def _criar_tabela(itens: Sequence[Item], capacidade: int) -> list[list[int]]:

	quantidade_itens = len(itens)
	tabela = [[0 for _ in range(capacidade + 1)] for _ in range(quantidade_itens + 1)]

	for i in range(1, quantidade_itens + 1):
		item_atual = itens[i - 1]
		for c in range(capacidade + 1):
			melhor_sem_item = tabela[i - 1][c]
			if item_atual.peso > c:
				tabela[i][c] = melhor_sem_item
				continue

			melhor_com_item = tabela[i - 1][c - item_atual.peso] + item_atual.valor
			tabela[i][c] = max(melhor_sem_item, melhor_com_item)

	return tabela


def _reconstruir_itens(
	itens: Sequence[Item], tabela: list[list[int]], capacidade: int
) -> list[Item]:

	selecionados: list[Item] = []
	c = capacidade

	for i in range(len(itens), 0, -1):
		if tabela[i][c] == tabela[i - 1][c]:
			continue

		item_escolhido = itens[i - 1]
		selecionados.append(item_escolhido)
		c -= item_escolhido.peso

		if c == 0:
			break

	selecionados.reverse()
	return selecionados

def resolver_mochila_prog_dinamica(
	itens: Sequence[Item], capacidade: int
) -> ResultadoMochila:

	_validar_entrada(itens, capacidade)

	if capacidade == 0 or not itens:
		return ResultadoMochila(
			valor_otimo=0,
			itens_selecionados=[],
			peso_total=0,
			valor_total=0,
		)

	tabela = _criar_tabela(itens, capacidade)
	itens_selecionados = _reconstruir_itens(itens, tabela, capacidade)

	peso_total = sum(item.peso for item in itens_selecionados)
	valor_total = sum(item.valor for item in itens_selecionados)
	valor_otimo = tabela[len(itens)][capacidade]

	return ResultadoMochila(
		valor_otimo=valor_otimo,
		itens_selecionados=itens_selecionados,
		peso_total=peso_total,
		valor_total=valor_total,
	)
