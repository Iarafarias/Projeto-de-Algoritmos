"""Validacao automatica das instancias da Mochila 0-1.

Este modulo valida estrutura, consistencia, requisitos do edital e
reprodutibilidade das instancias geradas.
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
import json
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.gerador.random_instancias import gerar_instancia_aleatoria
from src.gerador.random_instancias import SIZE_SPECS


INSTANCES_PER_SIZE = 5
ITEM_MIN = 1
ITEM_MAX = 100
CAPACITY_FACTOR = 50


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Representa uma inconsistencia encontrada durante a validacao."""

    severity: str
    code: str
    instance_path: str
    detail: str


@dataclass(slots=True)
class ValidationReport:
    """Consolida o resultado da validacao completa."""

    total_instances: int = 0
    total_items: int = 0
    checks: list[str] = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return len(self.issues)

    @property
    def approved(self) -> bool:
        return self.error_count == 0


class InstanceValidationError(Exception):
    """Erro de leitura/estrutura de arquivo de instancia."""


def _list_instance_files(instances_root: Path) -> list[tuple[str, Path]]:
    """Lista arquivos esperados por grupo de tamanho (I1..I5)."""

    expected: list[tuple[str, Path]] = []
    for group_label in SIZE_SPECS:
        for index in range(1, INSTANCES_PER_SIZE + 1):
            path = instances_root / group_label / f"instance_{index:02d}.json"
            expected.append((group_label, path))
    return expected


def _load_json(path: Path) -> dict[str, Any]:
    """Carrega um arquivo JSON de instancia."""

    if not path.exists():
        raise InstanceValidationError(f"Arquivo ausente: {path}")

    try:
        with path.open("r", encoding="utf-8") as file_handle:
            data = json.load(file_handle)
    except json.JSONDecodeError as exc:
        raise InstanceValidationError(f"JSON invalido em {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise InstanceValidationError(f"Estrutura raiz invalida em {path}.")

    return data


def _require_field(
    report: ValidationReport,
    payload: dict[str, Any],
    field_name: str,
    instance_path: Path,
) -> Any | None:
    """Retorna campo obrigatorio ou registra erro."""

    if field_name not in payload:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="MISSING_FIELD",
                instance_path=str(instance_path),
                detail=f"Campo obrigatorio ausente: {field_name}.",
            )
        )
        return None
    return payload[field_name]


def _validate_expected_size(
    report: ValidationReport,
    group_label: str,
    instance_path: Path,
    quantity: Any,
) -> None:
    """Valida quantidade de itens esperada por grupo I1..I5."""

    expected = SIZE_SPECS[group_label]
    if not isinstance(quantity, int):
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="INVALID_QUANTITY_TYPE",
                instance_path=str(instance_path),
                detail=f"quantidade_itens deve ser inteiro. Recebido: {type(quantity).__name__}.",
            )
        )
        return

    if quantity != expected:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="WRONG_ITEM_COUNT",
                instance_path=str(instance_path),
                detail=f"Esperado {expected} itens para {group_label}, encontrado {quantity}.",
            )
        )


def _validate_capacity(
    report: ValidationReport,
    instance_path: Path,
    quantity: Any,
    capacity: Any,
) -> None:
    """Valida regra W = 50 x n."""

    if not isinstance(capacity, int) or not isinstance(quantity, int):
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="INVALID_CAPACITY_OR_QUANTITY_TYPE",
                instance_path=str(instance_path),
                detail="capacidade_mochila e quantidade_itens devem ser inteiros.",
            )
        )
        return

    expected_capacity = CAPACITY_FACTOR * quantity
    if capacity != expected_capacity:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="WRONG_CAPACITY",
                instance_path=str(instance_path),
                detail=f"Capacidade invalida. Esperado {expected_capacity}, encontrado {capacity}.",
            )
        )


def _validate_items(
    report: ValidationReport,
    instance_path: Path,
    items: Any,
    quantity: Any,
) -> None:
    """Valida estrutura e dominio dos itens."""

    if not isinstance(items, list):
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="INVALID_ITEMS_TYPE",
                instance_path=str(instance_path),
                detail="Campo itens deve ser uma lista.",
            )
        )
        return

    if isinstance(quantity, int) and len(items) != quantity:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="ITEM_LIST_SIZE_MISMATCH",
                instance_path=str(instance_path),
                detail=f"quantidade_itens={quantity}, mas len(itens)={len(items)}.",
            )
        )

    seen_ids: set[int] = set()
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INVALID_ITEM_STRUCTURE",
                    instance_path=str(instance_path),
                    detail=f"Item #{index} nao e um objeto JSON.",
                )
            )
            continue

        item_id = item.get("id")
        peso = item.get("peso")
        valor = item.get("valor")

        if item_id is None or peso is None or valor is None:
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INCOMPLETE_ITEM",
                    instance_path=str(instance_path),
                    detail=f"Item #{index} incompleto: exige id, peso e valor.",
                )
            )
            continue

        if not isinstance(item_id, int) or item_id <= 0:
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INVALID_ITEM_ID",
                    instance_path=str(instance_path),
                    detail=f"Item #{index} com id invalido: {item_id}.",
                )
            )
        elif item_id in seen_ids:
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="DUPLICATE_ITEM_ID",
                    instance_path=str(instance_path),
                    detail=f"ID duplicado detectado: {item_id}.",
                )
            )
        else:
            seen_ids.add(item_id)

        if not isinstance(peso, int):
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INVALID_WEIGHT_TYPE",
                    instance_path=str(instance_path),
                    detail=f"Item {item_id}: peso deve ser inteiro.",
                )
            )
        elif not (ITEM_MIN <= peso <= ITEM_MAX):
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INVALID_WEIGHT_RANGE",
                    instance_path=str(instance_path),
                    detail=f"Item {item_id}: peso fora de [1,100], valor={peso}.",
                )
            )

        if not isinstance(valor, int):
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INVALID_VALUE_TYPE",
                    instance_path=str(instance_path),
                    detail=f"Item {item_id}: valor deve ser inteiro.",
                )
            )
        elif not (ITEM_MIN <= valor <= ITEM_MAX):
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="INVALID_VALUE_RANGE",
                    instance_path=str(instance_path),
                    detail=f"Item {item_id}: valor fora de [1,100], valor={valor}.",
                )
            )


def _validate_seed_presence_and_uniqueness(
    report: ValidationReport,
    group_label: str,
    group_seeds: list[int],
    instance_path: Path,
    seed: Any,
) -> None:
    """Valida seed presente e sem repeticao dentro do grupo."""

    if seed is None:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="MISSING_SEED",
                instance_path=str(instance_path),
                detail="Campo seed ausente.",
            )
        )
        return

    if not isinstance(seed, int):
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="INVALID_SEED_TYPE",
                instance_path=str(instance_path),
                detail=f"Seed deve ser inteiro. Recebido {type(seed).__name__}.",
            )
        )
        return

    if seed in group_seeds:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="DUPLICATE_SEED_IN_GROUP",
                instance_path=str(instance_path),
                detail=f"Seed repetida no grupo {group_label}: {seed}.",
            )
        )
        return

    group_seeds.append(seed)


def _validate_reproducibility(
    report: ValidationReport,
    group_label: str,
    instance_path: Path,
    payload: dict[str, Any],
) -> None:
    """Regera instancia com mesma seed e compara pesos/valores/quantidade."""

    seed = payload.get("seed")
    quantity = payload.get("quantidade_itens")
    identifier = payload.get("identificador")

    if not isinstance(seed, int) or not isinstance(quantity, int):
        return

    try:
        index_str = str(instance_path.stem).split("_")[-1]
        instance_index = int(index_str)
    except ValueError:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="INVALID_INSTANCE_NAME",
                instance_path=str(instance_path),
                detail="Nome de arquivo nao permite extrair indice da instancia.",
            )
        )
        return

    regenerated = gerar_instancia_aleatoria(
        instance_label=group_label,
        instance_index=instance_index,
        quantidade_itens=quantity,
        seed=seed,
    )

    original_items = payload.get("itens")
    if not isinstance(original_items, list):
        return

    regenerated_pairs = [(item.peso, item.valor) for item in regenerated.itens]
    original_pairs: list[tuple[int, int]] = []
    for item in original_items:
        if isinstance(item, dict) and isinstance(item.get("peso"), int) and isinstance(item.get("valor"), int):
            original_pairs.append((item["peso"], item["valor"]))

    if len(original_pairs) != len(regenerated_pairs):
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="REPRO_ITEM_COUNT_MISMATCH",
                instance_path=str(instance_path),
                detail=(
                    "Reproducibilidade falhou na quantidade de itens: "
                    f"original={len(original_pairs)}, regenerado={len(regenerated_pairs)}."
                ),
            )
        )
        return

    if original_pairs != regenerated_pairs:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="REPRO_DATA_MISMATCH",
                instance_path=str(instance_path),
                detail=(
                    "Reproducibilidade falhou: pesos/valores diferem ao regenerar "
                    f"com a mesma seed {seed}."
                ),
            )
        )

    if isinstance(identifier, str) and identifier != regenerated.identificador:
        report.issues.append(
            ValidationIssue(
                severity="CRITICAL",
                code="REPRO_IDENTIFIER_MISMATCH",
                instance_path=str(instance_path),
                detail=(
                    "Reproducibilidade falhou no identificador: "
                    f"original={identifier}, regenerado={regenerated.identificador}."
                ),
            )
        )


def validate_instances(instances_root: Path | None = None) -> ValidationReport:
    """Executa validacao completa das instancias aleatorias do projeto."""

    root = instances_root or Path("src/dados/instancias")
    report = ValidationReport()

    report.checks.extend(
        [
            "Validacao estrutural de arquivos JSON.",
            "Validacao de quantidades por grupo (I1..I5).",
            "Validacao de pesos e valores no intervalo [1,100].",
            "Validacao da capacidade W = 50 x n.",
            "Validacao de seeds (presenca e unicidade por grupo).",
            "Validacao de consistencia de itens (campos obrigatorios e IDs unicos).",
            "Validacao de reprodutibilidade por regeneracao com mesma seed.",
        ]
    )

    seed_registry: dict[str, list[int]] = {label: [] for label in SIZE_SPECS}
    expected_files = _list_instance_files(root)

    for group_label, instance_path in expected_files:
        report.total_instances += 1

        try:
            payload = _load_json(instance_path)
        except InstanceValidationError as exc:
            report.issues.append(
                ValidationIssue(
                    severity="CRITICAL",
                    code="STRUCTURAL_FILE_ERROR",
                    instance_path=str(instance_path),
                    detail=str(exc),
                )
            )
            continue

        quantity = _require_field(report, payload, "quantidade_itens", instance_path)
        capacity = _require_field(report, payload, "capacidade_mochila", instance_path)
        seed = _require_field(report, payload, "seed", instance_path)
        items = _require_field(report, payload, "itens", instance_path)
        _require_field(report, payload, "identificador", instance_path)

        if isinstance(quantity, int):
            report.total_items += quantity

        _validate_expected_size(report, group_label, instance_path, quantity)
        _validate_capacity(report, instance_path, quantity, capacity)
        _validate_seed_presence_and_uniqueness(
            report,
            group_label,
            seed_registry[group_label],
            instance_path,
            seed,
        )
        _validate_items(report, instance_path, items, quantity)
        _validate_reproducibility(report, group_label, instance_path, payload)

    return report


def _format_report(report: ValidationReport) -> str:
    """Formata um relatorio textual objetivo para terminal."""

    lines: list[str] = []
    lines.append("=== RELATORIO DE VALIDACAO DE INSTANCIAS ===")
    lines.append(f"Instancias analisadas: {report.total_instances}")
    lines.append(f"Itens analisados: {report.total_items}")
    lines.append(f"Erros encontrados: {report.error_count}")
    lines.append("")
    lines.append("Verificacoes executadas:")
    for check in report.checks:
        lines.append(f"- {check}")

    lines.append("")
    if report.issues:
        lines.append("Inconsistencias detectadas:")
        for issue in report.issues:
            lines.append(
                f"- [{issue.severity}] {issue.code} | {issue.instance_path} | {issue.detail}"
            )
        lines.append("")
        lines.append("Resultado final: REPROVADO")
    else:
        lines.append("Inconsistencias detectadas: nenhuma")
        lines.append("Resultado final: APROVADO")

    return "\n".join(lines)


def main() -> int:
    """Ponto de entrada CLI para validacao completa."""

    report = validate_instances()
    print(_format_report(report))
    return 0 if report.approved else 1


if __name__ == "__main__":
    raise SystemExit(main())
