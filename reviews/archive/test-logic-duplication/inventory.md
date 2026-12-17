# Test module inventory

89 modules, 636 test functions, 8654 lines. Parameterized pytest items are not counted.

This is a full source census with file-level triage. Finding IDs refer to [the audit](README.md); absence of an ID is not a claim that every assertion is ideal.

## Native semantic audits

Keep mutation controls; replace duplicated rules selectively; remove count-based completeness.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_analysis_credibility.py](../../tests/test_analysis_credibility.py) | 13 | 137 |  |
| [tests/test_architecture_quality.py](../../tests/test_architecture_quality.py) | 8 | 84 |  |
| [tests/test_configuration_budgets.py](../../tests/test_configuration_budgets.py) | 9 | 110 | F4 |
| [tests/test_decision_management.py](../../tests/test_decision_management.py) | 12 | 134 |  |
| [tests/test_namespace_structure.py](../../tests/test_namespace_structure.py) | 3 | 50 |  |
| [tests/test_oosem_audit.py](../../tests/test_oosem_audit.py) | 6 | 81 |  |
| [tests/test_requirement_quality.py](../../tests/test_requirement_quality.py) | 2 | 39 |  |
| [tests/test_safety_reliability.py](../../tests/test_safety_reliability.py) | 7 | 84 |  |
| [tests/test_verification_evidence.py](../../tests/test_verification_evidence.py) | 10 | 110 |  |

## CLI and value decoding

Use typed calls and isolated native edits; keep boundary cases and justified independent arithmetic.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_appendage_credibility.py](../../tests/test_appendage_credibility.py) | 2 | 33 |  |
| [tests/test_challenge_baseline.py](../../tests/test_challenge_baseline.py) | 2 | 22 |  |
| [tests/test_energy.py](../../tests/test_energy.py) | 14 | 156 | F3,F7 |
| [tests/test_passage_exposure.py](../../tests/test_passage_exposure.py) | 2 | 31 |  |
| [tests/test_recovery_trade.py](../../tests/test_recovery_trade.py) | 4 | 58 | F3 |
| [tests/test_reliability.py](../../tests/test_reliability.py) | 12 | 154 | F3 |
| [tests/test_sail_trade.py](../../tests/test_sail_trade.py) | 2 | 54 |  |
| [tests/test_sailing_performance.py](../../tests/test_sailing_performance.py) | 13 | 166 | F3,F7 |
| [tests/test_srr_basis.py](../../tests/test_srr_basis.py) | 2 | 24 | F3,F7 |
| [tests/test_weather.py](../../tests/test_weather.py) | 5 | 97 | F3,F8 |

## Publication and semantic inventories

Query native identities for semantics; keep separate rendered-output checks.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_aerodynamic_figures.py](../../tests/test_aerodynamic_figures.py) | 1 | 17 |  |
| [tests/test_course_map.py](../../tests/test_course_map.py) | 2 | 39 |  |
| [tests/test_design_explorer.py](../../tests/test_design_explorer.py) | 1 | 32 |  |
| [tests/test_development_risks.py](../../tests/test_development_risks.py) | 3 | 41 |  |
| [tests/test_documentation.py](../../tests/test_documentation.py) | 3 | 60 |  |
| [tests/test_inline_views.py](../../tests/test_inline_views.py) | 9 | 92 |  |
| [tests/test_relationship_semantics.py](../../tests/test_relationship_semantics.py) | 8 | 173 | F2 |
| [tests/test_requirements.py](../../tests/test_requirements.py) | 12 | 221 | F1,F2 |
| [tests/test_risk_cube.py](../../tests/test_risk_cube.py) | 4 | 41 |  |
| [tests/test_wind_sensing.py](../../tests/test_wind_sensing.py) | 7 | 107 | F2 |

## Behavior and requirement scenarios

Keep explicit expected outcomes, missing inputs, event order and persistence; consolidate data only.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_behavior_contracts.py](../../tests/test_behavior_contracts.py) | 13 | 139 |  |
| [tests/test_class_specific_detection.py](../../tests/test_class_specific_detection.py) | 9 | 103 |  |
| [tests/test_course.py](../../tests/test_course.py) | 5 | 80 |  |
| [tests/test_course_recovery.py](../../tests/test_course_recovery.py) | 12 | 114 |  |
| [tests/test_encounter_continuation.py](../../tests/test_encounter_continuation.py) | 8 | 86 |  |
| [tests/test_encounter_envelope.py](../../tests/test_encounter_envelope.py) | 10 | 138 |  |
| [tests/test_executable_requirements.py](../../tests/test_executable_requirements.py) | 11 | 120 | F6 |
| [tests/test_interface_contracts.py](../../tests/test_interface_contracts.py) | 6 | 95 |  |
| [tests/test_location_traffic.py](../../tests/test_location_traffic.py) | 5 | 64 |  |
| [tests/test_maneuver_dynamics.py](../../tests/test_maneuver_dynamics.py) | 12 | 165 |  |
| [tests/test_mission_execution.py](../../tests/test_mission_execution.py) | 19 | 174 |  |
| [tests/test_mission_logic.py](../../tests/test_mission_logic.py) | 19 | 216 | F8 |
| [tests/test_navigation_integration.py](../../tests/test_navigation_integration.py) | 15 | 168 |  |
| [tests/test_perception.py](../../tests/test_perception.py) | 11 | 112 |  |
| [tests/test_routing.py](../../tests/test_routing.py) | 6 | 55 |  |
| [tests/test_structural_acceptance.py](../../tests/test_structural_acceptance.py) | 6 | 62 |  |
| [tests/test_trajectories.py](../../tests/test_trajectories.py) | 2 | 23 |  |

## Numerical methods and independent checks

Keep independent oracles, convergence and parity; distinguish fixtures from current design inputs.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_concept_mission.py](../../tests/test_concept_mission.py) | 3 | 50 |  |
| [tests/test_continuation.py](../../tests/test_continuation.py) | 8 | 124 |  |
| [tests/test_coupled_operation.py](../../tests/test_coupled_operation.py) | 19 | 275 |  |
| [tests/test_coupled_sizing.py](../../tests/test_coupled_sizing.py) | 6 | 97 |  |
| [tests/test_design_frontier.py](../../tests/test_design_frontier.py) | 3 | 47 |  |
| [tests/test_finite_sections.py](../../tests/test_finite_sections.py) | 6 | 60 |  |
| [tests/test_geometry_export.py](../../tests/test_geometry_export.py) | 3 | 39 |  |
| [tests/test_hull_resistance.py](../../tests/test_hull_resistance.py) | 8 | 104 |  |
| [tests/test_hydrostatics.py](../../tests/test_hydrostatics.py) | 8 | 114 |  |
| [tests/test_integrated_candidate.py](../../tests/test_integrated_candidate.py) | 13 | 134 |  |
| [tests/test_marine_libraries.py](../../tests/test_marine_libraries.py) | 2 | 23 |  |
| [tests/test_surface_environment.py](../../tests/test_surface_environment.py) | 13 | 173 |  |
| [tests/test_wave_performance.py](../../tests/test_wave_performance.py) | 9 | 146 |  |
| [tests/test_wing_heel.py](../../tests/test_wing_heel.py) | 4 | 57 |  |

## Evidence and configuration

Preserve frozen evidence; replace current policy recomputation and incidental counts selectively.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_acoustic_equipment.py](../../tests/test_acoustic_equipment.py) | 2 | 26 |  |
| [tests/test_candidate_energy_budget.py](../../tests/test_candidate_energy_budget.py) | 3 | 36 |  |
| [tests/test_coupled_evidence.py](../../tests/test_coupled_evidence.py) | 5 | 89 |  |
| [tests/test_current_sizing.py](../../tests/test_current_sizing.py) | 5 | 86 | F5 |
| [tests/test_named_configuration.py](../../tests/test_named_configuration.py) | 7 | 104 | F8 |
| [tests/test_navigation_campaign.py](../../tests/test_navigation_campaign.py) | 2 | 28 |  |
| [tests/test_recorded_evidence.py](../../tests/test_recorded_evidence.py) | 5 | 61 |  |
| [tests/test_srr_current.py](../../tests/test_srr_current.py) | 1 | 19 |  |
| [tests/test_wing_analysis.py](../../tests/test_wing_analysis.py) | 2 | 35 |  |

## Runtime and integration contracts

Keep adapter, provenance, cache, serialization and failure-path tests; reuse the existing native loader.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [tests/test_avoidance_failures.py](../../tests/test_avoidance_failures.py) | 5 | 97 |  |
| [tests/test_declarative_studies.py](../../tests/test_declarative_studies.py) | 20 | 358 |  |
| [tests/test_design_boundary.py](../../tests/test_design_boundary.py) | 4 | 58 |  |
| [tests/test_failure_companion.py](../../tests/test_failure_companion.py) | 9 | 116 |  |
| [tests/test_model_contracts.py](../../tests/test_model_contracts.py) | 6 | 105 |  |
| [tests/test_native_kernel.py](../../tests/test_native_kernel.py) | 3 | 42 |  |
| [tests/test_projection_sections.py](../../tests/test_projection_sections.py) | 6 | 96 |  |
| [tests/test_protocol_values.py](../../tests/test_protocol_values.py) | 4 | 39 |  |
| [tests/test_search_discovery.py](../../tests/test_search_discovery.py) | 4 | 67 |  |
| [tests/test_shared_analysis_namespace.py](../../tests/test_shared_analysis_namespace.py) | 3 | 49 |  |
| [tests/test_study_cli.py](../../tests/test_study_cli.py) | 4 | 63 |  |
| [tests/test_testing.py](../../tests/test_testing.py) | 9 | 126 |  |
| [tests/test_typed_operating.py](../../tests/test_typed_operating.py) | 6 | 88 |  |
| [tests/test_upstream_client.py](../../tests/test_upstream_client.py) | 7 | 111 | F9 |

## Reusable packages and example

Keep portable ABI, discovery, dataclass and installed-example checks.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [examples/thermal/tests/test_thermal.py](../../examples/thermal/tests/test_thermal.py) | 4 | 34 |  |
| [packages/opensysml-python-extensions/tests/test_dataclasses.py](../../packages/opensysml-python-extensions/tests/test_dataclasses.py) | 9 | 168 |  |
| [packages/sysml-python/tests/test_discovery.py](../../packages/sysml-python/tests/test_discovery.py) | 4 | 73 |  |
| [packages/sysml-python/tests/test_native.py](../../packages/sysml-python/tests/test_native.py) | 11 | 171 |  |
| [packages/sysml-python/tests/test_project.py](../../packages/sysml-python/tests/test_project.py) | 20 | 373 |  |

## Navigation rule experiment

Keep native rule cases and transport/composition checks; do not derive expected decisions from the tested rules.

| Module | Tests | Lines | Detailed findings |
| --- | ---: | ---: | --- |
| [experiments/inland-navigation/test_navigation.py](../../experiments/inland-navigation/test_navigation.py) | 14 | 132 |  |
