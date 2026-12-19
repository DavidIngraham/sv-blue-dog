"""Native schema discovery preserves the numerical boundary without API exports."""
import os
import pytest
from sysml_python.backends.opensysml import OpenSysML


@pytest.fixture
def backend(tmp_path):
    executable = os.environ.get('OPENSYSML_BINARY')
    if not executable:
        pytest.skip('Set OPENSYSML_BINARY to the pinned compiler')
    source = tmp_path / 'model.sysml'
    source.write_text("""package Example {
        private import ScalarValues::*;
        attribute def Record { attribute z : Real; attribute a : Real default 2.5; }
        calc def Pair {
            in z : Real[2] ordered nonunique;
            in a : Real default 3;
            attribute zValue : Real = z#(2)*a;
            attribute aValue : Real = z#(1)*a;
            return result : Real[2] ordered nonunique;
            (zValue, aValue)
        }
    }""")
    with OpenSysML(executable, (source,)) as value:
        yield value


def test_native_discovery_keeps_declaration_and_return_order_without_export(backend, monkeypatch):
    def no_cli(*args):
        raise AssertionError('Schema discovery must not export or invoke the CLI')
    monkeypatch.setattr(backend, 'run', no_cli)
    assert backend.describe('Example::Pair') == {
        'definition': 'Example::Pair',
        'inputs': [{'name': 'z', 'shape': [2]}, {'name': 'a', 'shape': [], 'default': 3}],
        'outputs': [{'name': 'zValue'}, {'name': 'aValue'}]}
    assert backend.record('Example::Record') == {
        'sysml_id': 'Example::Record', 'fields': ['z', 'a'], 'defaults': {'a': 2.5}}


@pytest.mark.parametrize('before,after,message', [
    ('in a : Real default 3;', 'in a : Real = 3;', 'bound record fields or inputs'),
    ('in a : Real default 3;', 'in a : Real default 1+2;', 'nonliteral defaults'),
    ('in a : Real default 3;', 'in a : Integer;', 'Unsupported numerical type'),
    ('in z : Real[2]', 'in z : Real[1..2]', 'Variable multiplicity'),
    ('(zValue, aValue)', '(zValue, aValue+1)', 'name each returned quantity'),
])
def test_native_discovery_refuses_unsupported_interfaces(backend, before, after, message):
    source = backend.sources[0]
    source.write_text(source.read_text().replace(before, after))
    with pytest.raises((ValueError, NotImplementedError), match=message):
        backend.describe('Example::Pair')


def test_missing_definition_is_an_explicit_schema_error(backend):
    with pytest.raises(ValueError, match='Expected a calculation'):
        backend.describe('Example::Missing')


def test_analysis_defaults_use_typed_values_without_cli_text(backend, monkeypatch):
    backend.sources[0].write_text("""package Example {
        private import ScalarValues::*;
        analysis Defaults {
            out attribute scalar : Real = 2.0;
            out attribute values : Real[2] ordered nonunique = (3.0, 4.0);
            out attribute fraction : Rational = 1/3;
        }
    }""")
    def no_cli(*args):
        raise AssertionError('Analysis defaults must use typed native results')
    monkeypatch.setattr(backend, 'run', no_cli)
    assert backend.analysis_values('Example::Defaults') == {
        'scalar': 2.0, 'values': [3.0, 4.0], 'fraction': 1/3}
