"""Native OpenSysML schema queries and C compilation; no project conventions."""
import hashlib
import json
import math
import os
import subprocess
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class OpenSysML:
    def __init__(self, executable, sources):
        self.executable = Path(executable).resolve()
        self.sources = tuple(Path(p).resolve() for p in sources)
        self._connection = None
        self._model = None
        self._properties = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self._connection is not None:
            self._connection.close()
        self._connection = self._model = None
        self._properties.clear()

    @property
    def model(self):
        if self._model is None:
            from opensysml import Connection
            previous = os.environ.get('OPENSYSML_BINARY')
            os.environ['OPENSYSML_BINARY'] = str(self.executable.with_name('sysml-grpc' + self.executable.suffix))
            try:
                self._connection = Connection(require_capabilities=('parse_sources', 'type_facts', 'symbol_members', 'element_properties', 'symbol_lookup_kind'))
                self._model = self._connection.parse_sources(self.sources, strict=True)
            except BaseException:
                self.close()
                raise
            finally:
                if previous is None:
                    os.environ.pop('OPENSYSML_BINARY', None)
                else:
                    os.environ['OPENSYSML_BINARY'] = previous
        return self._model

    def read(self, element, *names):
        lookup = {'name': element} if isinstance(element, str) else {'id': element.id}
        key = (*lookup.items(), names)
        if key not in self._properties:
            properties = self.model.element_properties(None, *names, **lookup)
            if properties.excluded_documents:
                raise ValueError(f'Incomplete native schema: {properties.excluded_documents}')
            for prop in properties:
                if not prop.supported:
                    raise ValueError(f'{element}: {prop.unsupported}')
            self._properties[key] = properties
        return self._properties[key]

    def run(self, *arguments):
        # Repeating the absolute checkout prefix for every model exceeds the
        # Windows process command-line limit. Keep other drives absolute.
        cwd = Path.cwd()
        sources = [p.relative_to(cwd) if os.name == 'nt' and p.is_relative_to(cwd) else p
                   for p in self.sources]
        result = subprocess.run([str(self.executable), *map(str, sources), *map(str, arguments)],
                                capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            raise RuntimeError(f'OpenSysML failed ({result.returncode}): {result.stdout}\n{result.stderr}')
        return result.stdout

    def record_source(self, definitions):
        from opensysml_extensions import generate_source
        return generate_source(self.model, [p.read_text(encoding='utf-8') for p in self.sources],
                               selected=sorted(definitions))

    def real_shape(self, feature):
        symbol = self.model.get(id=feature.id)
        if symbol is None or symbol.type_facts is None or symbol.type_facts.resolved_id != 'ScalarValues::Real':
            raise ValueError(f'Unsupported numerical type: {feature}')
        bounds = symbol.multiplicity
        if bounds is None:
            return []
        if bounds.upper == '*':
            return [None]
        if not bounds.upper.isdigit() or int(bounds.upper) < 1:
            raise ValueError('Numerical vector needs a positive fixed multiplicity')
        if bounds.lower != bounds.upper:
            raise ValueError('Variable multiplicity is not a fixed vector')
        return [int(bounds.upper)]

    def feature_value(self, feature):
        values = [e for e in self.read(feature, 'ownedRelationship')['ownedRelationship'].elements
                  if e.metaclass == 'FeatureValue']
        if len(values) > 1:
            raise ValueError(f'{feature}: multiple feature values are unsupported')
        return self.read(values[0], 'value', 'isDefault') if values else None

    def literal_default(self, feature, binding):
        if not binding['isDefault'].value:
            raise ValueError(f'{feature}: bound record fields or inputs cannot be overridden')
        value = binding['value'].value
        if value.metaclass not in ('LiteralInteger', 'LiteralRational'):
            raise NotImplementedError(f'{feature}: nonliteral defaults require model evaluation')
        number = self.read(value, 'value')['value'].value
        if not isinstance(number, (int, float)) or not math.isfinite(number):
            raise ValueError('Default must be finite')
        return number

    def record(self, definition):
        symbol = self.model.get(name=definition)
        if symbol is None or symbol.kind not in ('attributeDef', 'partDef') or symbol.specializations:
            raise ValueError(f'{definition}: records require a direct part or attribute definition without inheritance')
        members = self.read(definition, 'ownedMember')['ownedMember'].elements
        if any(e.metaclass.endswith('Usage') and e.metaclass not in ('AttributeUsage', 'MetadataUsage') for e in members):
            raise ValueError(f'{definition}: nested or non-attribute record features are unsupported')
        fields = [e for e in members if e.metaclass == 'AttributeUsage']
        if not fields or any(self.real_shape(e) for e in fields):
            raise ValueError(f'{definition}: record requires scalar Real attributes')
        names = [self.model.get(id=e.id).name for e in fields]
        defaults = {name: self.literal_default(e, binding) for name, e in zip(names, fields)
                    if (binding := self.feature_value(e)) is not None}
        return {'sysml_id': definition, 'fields': names, 'defaults': defaults}

    def describe(self, definition, *, output_definition=None):
        symbol = self.model.get(name=definition)
        if symbol is None or symbol.kind != 'calcDef':
            raise ValueError(f'Expected a calculation: {definition}')
        if symbol.specializations:
            raise ValueError(f'{definition}: inherited calculation schemas are not supported')
        inputs = []
        for feature in self.read(definition, 'input')['input'].elements:
            field = {'name': self.model.get(id=feature.id).name, 'shape': self.real_shape(feature)}
            if (binding := self.feature_value(feature)) is not None:
                field['default'] = self.literal_default(feature, binding)
            inputs.append(field)
        props = self.read(output_definition or definition, 'result', 'ownedMember')
        results = props['result'].elements
        members = props['ownedMember'].elements
        if len(results) != 1 or results[0] not in members:
            raise ValueError(f'{definition}: expected one declared return')
        shape = self.real_shape(results[0])
        if not shape:
            outputs = [{'name': self.model.get(id=results[0].id).name}]
        else:
            expression = members[-1]
            if expression.metaclass == 'OperatorExpression' and self.read(expression, 'operator')['operator'].value == ',':
                items = self.read(expression, 'argument')['argument'].elements
            elif shape == [1] and expression.metaclass == 'FeatureReferenceExpression':
                items = [expression]
            else:
                raise ValueError(f'{definition}: vector return needs an explicit named tuple or output_definition')
            if any(item.metaclass != 'FeatureReferenceExpression' for item in items):
                raise ValueError(f'{definition}: name each returned quantity')
            outputs = [{'name': self.model.get(id=self.read(item, 'referent')['referent'].value.id).name} for item in items]
            if shape[0] is not None and shape[0] != len(outputs):
                raise ValueError('Return multiplicity differs from named tuple')
        if len({f['name'] for f in outputs}) != len(outputs):
            raise ValueError('Duplicate output names')
        return {'definition': definition, 'inputs': inputs, 'outputs': outputs}

    def analysis_values(self, definition):
        from fractions import Fraction
        result = self.model.run_analysis(definition)
        if not result:
            raise ValueError(f'Model default evaluation failed: {definition}')
        def value(v):
            return [value(x) for x in v] if isinstance(v, (list, tuple)) else float(v) if isinstance(v, Fraction) else v
        return {name: value(v) for name, v in result.outputs.items()}

    def compile(self, definition, output):
        if not any((binding := self.feature_value(f)) is not None and binding['isDefault'].value
                   for f in self.read(definition, 'input')['input'].elements):
            self.run('-compile', definition, '-source', '-o', output)
            return
        # This workaround alone needs an export; normal schemas never do.
        elements = json.loads(self.run('-convert', 'api-json'))
        by_id = {e['@id']: e for e in elements}
        calculation = next(e for e in elements if e.get('qualifiedName') == definition)
        removed = set()
        for ref in calculation.get('ownedMember', []):
            feature = by_id[ref['@id']]
            if feature.get('direction') != 'in' or not feature.get('isDefault'):
                continue
            value = by_id[feature['value']['@id']]
            removed.update((value['@id'], value['owningRelationship']['@id']))
            feature.pop('value'); feature.pop('isDefault')
            for key in ('ownedRelationship', 'ownedMembership'):
                feature[key] = [r for r in feature.get(key, []) if r['@id'] not in removed]
        if not removed:
            self.run('-compile', definition, '-source', '-o', output)
            return
        projection = Path(output).with_suffix('.api.json')
        projection.write_text(json.dumps([e for e in elements if e['@id'] not in removed]), encoding='utf-8')
        OpenSysML(self.executable, (projection,)).run('-compile', definition, '-source', '-o', output)
