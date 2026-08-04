---
id: wiki-sources
type: hub
status: active
updated: 2026-08-03
sources:
  - docs
  - artifacts/results
---

# Sources

Catálogo de procedencia: especificaciones predeclaradas, contratos congelados y checkpoints de
resultados. **La síntesis vigente está en [[Lineages]] y el estado en [[PROJECT_STATE]]**, no
aquí. Los contratos predeclarados de cada lineage viven en `artifacts/freezes/`, y todo
resultado con hash en `artifacts/results/`; esta página sólo enlaza los que un lector humano
buscaría primero.

## Especificaciones focales

- [[docs/research/M03_LINEAGE_003_CROSS_VENUE_FUNDING_SPEC|Lineage-003 spec]]
- [[docs/research/M03_LINEAGE_005_UNCONDITIONAL_CARRY_SPEC|Lineage-005 carry spec]]
- [[docs/research/M03_LINEAGE_006_INVERSE_CARRY_SPEC|Lineage-006 inverse spec]]
- [[docs/research/M03_LINEAGE_006_INVERSE_CARRY_V2_CORRECTION|Lineage-006 v2 correction]]
- [[docs/research/M03_LINEAGE_006_BINANCE_OPERABILITY_SPEC|Binance operability spec]]
- [[docs/research/M03_LINEAGE_007_CAUSAL_FUNDING_HYSTERESIS_SPEC|Lineage-007 spec]]
- [[docs/research/M03_LINEAGE_007_ROBUSTNESS_SPEC|Lineage-007 robustness spec]]
- [[docs/research/M03_LINEAGE_007_RELIABILITY_STRESS_SPEC|Lineage-007 reliability spec]]
- [[docs/research/M03_LINEAGE_007_SELECTION_FREEZE_SPEC|Lineage-007 freeze spec]]
- [[docs/research/M03_LINEAGE_007_SELECTION_EXECUTION_PROTOCOL|Lineage-007 selection protocol]]
- [[docs/research/M03_LINEAGE_008_DIVERSIFIED_TREND_SPEC|Lineage-008 trend spec]]
- [[docs/research/M03_LINEAGE_009_OI_LIQUIDATION_REVERSAL_SPEC|Lineage-009 OI spec]]
- [[docs/research/M03_BINANCE_DEMO_PORTFOLIO_MARGIN_PREFLIGHT|Binance Demo PM preflight]]
- [[docs/research/M03_LINEAGE_021_CAUSAL_VOLATILITY_OVERLAY_SPEC|Lineage-021 DEVELOPMENT spec]]
- [[docs/research/M03_LINEAGE_021_SELECTION_2026H1_FREEZE_SPEC|Lineage-021 SELECTION freeze]]

## Resultados compactos

- [[artifacts/results/m03_lineage_007_freeze_checkpoint|Lineage-007 freeze checkpoint]]
- [[artifacts/results/m03_lineage_007_reliability_checkpoint|Lineage-007 reliability checkpoint]]
- [[artifacts/results/m03_lineage_007_selection_2025_checkpoint|Lineage-007 selection checkpoint]]
- [[artifacts/results/m03_lineage_008_checkpoint|Lineage-008 checkpoint]]
- [[artifacts/results/m03_lineage_009_checkpoint|Lineage-009 checkpoint]]
- [[artifacts/results/m03_post_selection_autonomous_checkpoint|Post-selection autonomous checkpoint]]
- [[artifacts/results/m03_binance_demo_portfolio_margin_checkpoint|Binance Demo PM checkpoint]]
- [[artifacts/results/m03_lineage_002_selection_checkpoint|B10 selection checkpoint]]
- [[artifacts/results/m04_vault_reconciliation_checkpoint|Vault reconciliation checkpoint]]
- [[artifacts/results/m05_llm_wiki_checkpoint|MISSION-05 wiki checkpoint]]
- [[artifacts/results/m05_selection_2025_provenance_correction|SELECTION 2025 provenance correction]]
- [[artifacts/results/m03_lineages_015_021_checkpoint|Lineages 015–021 checkpoint]]

## MISSION-06 y MISSION-07 — búsqueda, ejecución y frente operativo

- [[artifacts/results/m03_search_termination_analysis|Análisis de terminación de búsqueda]] — `SUPERSEDED`: la tesis best-of-K con K=23 quedó retirada por sobrepenalizar pruebas correlacionadas.
- [[artifacts/results/m03_signal_factory_screening_does_not_work|El screening industrial no funciona]] — 90 configuraciones, p=0.32.
- [[artifacts/results/m03_horizon_walk_forward_the_family_is_the_alpha|La familia es la alpha]] — el mapa de horizontes generaliza; su ranking interno no.
- [[artifacts/results/m03_breadth_from_new_symbols_is_refuted|Breadth desde símbolos nuevos, refutada]].
- [[artifacts/results/m03_tradfi_cross_asset_found_and_blocked|Cross-asset encontrado y bloqueado]] — 151 instrumentos `TRADIFI_PERPETUAL`, aplazados.
- [[artifacts/results/m03_drawdown_budget_is_satisfied_by_luck|El presupuesto de drawdown se satisface por suerte]].
- [[artifacts/results/m03_adaptive_policy_and_table_stability_checkpoint|Política online contra tabla estable]] — cero de cinco políticas superan la tabla manual.
- [[artifacts/results/m03_lineage_028_state_dependent_hold_checkpoint|Lineage-028 checkpoint]].
- [[artifacts/results/m03_lineage_026_idiosyncratic_gate_checkpoint|Lineage-026 checkpoint]].
- [[artifacts/results/m03_lineage_024_horizon_ridge_checkpoint|Lineage-024 checkpoint]].
- [[artifacts/results/m03_lineage_022_maximum_breadth_checkpoint|Lineage-022 checkpoint]].
- [[artifacts/results/m03_lineage_023_multi_mechanism_checkpoint|Lineage-023 checkpoint]].
- [[artifacts/results/m08_cold_start_resumption_test|Prueba de reanudación limpia MISSION-08]].

## Contratos y freezes

`artifacts/freezes/` conserva un contrato predeclarado por lineage, commiteado **antes** de
calcular el primer número, más los freezes de SELECTION. Los dos que gobiernan hoy son
`5d591fa4…` (2025, consumido) y `cb5fe635…` (2026H1, sellado). Véase [[Splits and Gates]].
