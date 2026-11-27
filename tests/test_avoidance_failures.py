"""Native causal model, gate behavior and publication checks."""
import re
import pytest
from tools.boat_analysis.model.runtime import model_files, ROOT
from tools.failure_analysis.runtime import connection, load_model as stock_model, native, sources, render_view, render_images

def load_model(paths=None):
    return stock_model(model_files() if paths is None else paths)

LEAVES = ('encounterDemand missedDetection lateObservation falseOrSwappedTrack '
          'wrongClassification wrongMotionPrediction wrongRuleAssessment noFeasibleCommand '
          'unsafeCourtesyChange steeringUnavailable sailControlUnavailable unobservedExecutionError '
          'sharedPowerLoss sharedComputeLoss unsafeAbortTransition inadequateRecoveryObservation '
          'noSafeRecoveryRoute recoveryTooLate').split()

@pytest.fixture(scope='module')
def cases():
    settings = {
        'clear': set(),
        'demandOnly': {'encounterDemand'},
        'primaryOnly': {'encounterDemand', 'steeringUnavailable'},
        'fallbackOnly': {'encounterDemand', 'noSafeRecoveryRoute'},
        'both': {'encounterDemand', 'steeringUnavailable', 'noSafeRecoveryRoute'},
        'commonPower': {'encounterDemand', 'sharedPowerLoss'},
        'commonCompute': {'encounterDemand', 'sharedComputeLoss'},
        'noDemand': {'sharedPowerLoss'},
    }
    parts = []
    for name, active in settings.items():
        fields = ''.join('occurrence :>> ' + leaf + ' { attribute :>> present = '
                         + str(leaf in active).lower() + '; }' for leaf in LEAVES)
        parts.append('occurrence ' + name + ' : BlueDog::Analyses::Safety::AvoidanceFailures::Exposure {' + fields + '}')
    source = 'package FailureProbe {' + ''.join(parts) + '}'
    return connection().parse_sources((*sources(model_files()),
                                      ('failure-probe.sysml', source)), strict=True)

@pytest.mark.parametrize('case,primary,fallback,top', [
    ('clear', False, False, False), ('demandOnly', False, False, False),
    ('primaryOnly', True, False, False), ('fallbackOnly', False, True, False),
    ('both', True, True, True), ('commonPower', True, True, True),
    ('commonCompute', True, True, True), ('noDemand', True, True, False),
])
def test_encounter_demand_and_complete_response_paths(cases, case, primary, fallback, top):
    result = cases.run_analysis('BlueDog::Analyses::Safety::AvoidanceFailures::EvaluateExposure',
                               subject='FailureProbe::' + case)
    assert result.outputs == dict(primaryUnavailable=primary,
                                  recoveryUnavailable=fallback,
                                  safeSeparationUnsupported=top)

@pytest.mark.parametrize('review,count,critical', [
    ('BlueDog::Analyses::Safety::DFMEA::starter', 15, 13),
    ('BlueDog::Analyses::Safety::AvoidanceFailures::functional', 17, 17),
    ('BlueDog::Analyses::Safety::AvoidanceFailures::concepts', 15, 15),
])
def test_open_actions_cannot_be_mistaken_for_accepted_safeguards(review, count, critical):
    result = load_model().run_analysis('FailureAnalysis::DesignFailureReview', subject=review)
    assert result.outputs == dict(modeCount=count, safetyCriticalCount=critical,
                                  unresolvedCriticalCount=critical, openActionCount=count,
                                  reviewReady=False)


def test_shared_cause_is_one_native_node_with_two_response_connections():
    view = render_view((*model_files(), ROOT/'tools/publishing/reference.sysml'), 'BlueDogFailureViews::SystemTreeView')
    nodes = {node.name.rsplit('::', 1)[-1]: node.id for node in view.nodes}
    for common in ['sharedPowerLoss', 'sharedComputeLoss']:
        targets = {edge.to_id for edge in view.edges if edge.from_id == nodes[common]}
        assert targets == {nodes['OR_primaryUnavailable'], nodes['OR_recoveryUnavailable']}
    assert len(nodes) == 6 and len(view.edges) == 7


def test_native_tables_resolve_event_references_and_diagrams_preserve_connectors():
    paths = (*model_files(), ROOT/'tools/publishing/reference.sysml')
    table = native('-render-document', 'BlueDogAvoidanceDocuments::functional', models=paths)
    assert 'A relevant target is not observed before the response deadline.' in table
    assert 'Sensor coverage or sensitivity is inadequate' in table
    assert '|  |' not in table
    concepts = native('-render-document', 'BlueDogAvoidanceDocuments::concepts', models=paths)
    assert 'Scanner stops or reports a false azimuth' in concepts
    assert 'AC-01' in concepts and 'SC-03' in concepts and '|  |' not in concepts
    for name, count in [('SystemTree', 7), ('PrimaryTree', 4), ('ScannerTree', 5)]:
        raw = native('-render-document', 'BlueDogFailureViews::'+name,
                     '-diagram-form', 'mermaid', models=paths)
        raw = render_images(raw, paths)
        edges = re.findall(r'(n\d+) --> (n\d+)(?:_gate)?', raw)
        assert len(edges) == count
        assert 'subgraph' not in raw and '_anchor' not in raw
        assert not re.search(r'n\d+\[.*(?:description|inputs)', raw)
        assert 'data:image/svg+xml;base64,' in raw
        assert ('[partial view]' in raw) == (name != 'ScannerTree')



def test_unassessed_exposure_does_not_default_to_safe():
    from opensysml.errors import AnalysisRunError
    with pytest.raises(AnalysisRunError):
        load_model().run_analysis('BlueDog::Analyses::Safety::AvoidanceFailures::EvaluateExposure',
                                  subject='BlueDog::Analyses::Safety::AvoidanceFailures::exposure')
