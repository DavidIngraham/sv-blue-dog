"""Limited fixture probe of public facts, not a production fault-tree renderer."""
import argparse, json, os, subprocess, sys
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
for name in ("client-source","stock","stock-service","fork-service","fixture","extensions","output"):
    parser.add_argument("--"+name,type=Path,required=True)
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(args.client_source.resolve()))
import opensysml

fixture=args.fixture.resolve()
paths=[fixture]+[args.extensions.resolve()/'libraries'/name for name in
                 ('FailureAnalysis.sysml','FailureAnalysisViews.sysml','OpenSysMLRenderings.sysml')]
export=subprocess.run([str(args.stock.resolve()),*map(str,paths),'-convert','api-json'],capture_output=True,text=True,timeout=180)
if export.returncode:raise RuntimeError(export.stderr)
(args.output/'stock-api.json').write_text(export.stdout)
rows=json.loads(export.stdout)
index={row['@id']:row for row in rows}
def refs(value):
    return [] if value is None else value if isinstance(value,list) else [value]
def canonical(ident):
    seen=set()
    while ident not in seen:
        seen.add(ident);row=index[ident];value=index.get(row.get('value',{}).get('@id'),{})
        if row.get('isReference') and value.get('@type')=='FeatureReferenceExpression':
            ident=value['referent']['@id']
        else:return ident
    raise ValueError('cyclic reference')
def selection(view):
    selected=[]
    for ref in index[view]['ownedImport']:
        expose=index[ref['@id']]
        if expose['@type']=='MembershipExpose':
            selected.append(index[expose['importedMembership']['@id']]['memberElement']['@id'])
        elif expose['@type']=='NamespaceExpose' and not expose.get('isRecursive'):
            selected.extend(ref['@id'] for ref in index[expose['importedNamespace']['@id']].get('ownedMember',[]))
        else:raise ValueError('unsupported exposure fixture form')
    return list(dict.fromkeys(selected))

os.environ['OPENSYSML_BINARY']=str(args.stock_service.resolve())
with opensysml.connect(require_capabilities=('element_properties',)) as stock:
    model=stock.parse_sources([(str(p),p.read_text()) for p in paths],strict=True)
    results={}
    for name in ('PowerSupply::tree','PowerSupply::partial','Reordered::tree','ReferenceCause::tree'):
        view=next(row for row in rows if row.get('qualifiedName')==name)
        chosen=selection(view['@id'])
        nodes={canonical(ident) for ident in chosen if index[ident]['@type']=='OccurrenceUsage'}
        edges=[];omitted=[];facts=[]
        for ident in chosen:
            if index[ident]['@type']!='ConnectionUsage':continue
            ends=stock.get_element_properties(model.hash,id=ident,properties=['connectorEnd'])['connectorEnd'].values
            roles={}
            for end in ends:
                data=stock.get_element_properties(model.hash,id=end.id,properties=['ownedRedefinition','ownedReferenceSubsetting'])
                role=end.qualified_name.rsplit('::',1)[-1]
                for redef in data['ownedRedefinition'].values:
                    inherited=stock.get_element_properties(model.hash,id=redef.id,properties=['redefinedFeature'])['redefinedFeature'].values
                    for value in inherited:
                        if value.qualified_name.startswith('CausationConnections::Causation::'):
                            role=value.qualified_name.rsplit('::',1)[-1]
                subsetting=data['ownedReferenceSubsetting'].values
                if len(subsetting)!=1:raise ValueError('missing native attachment')
                endpoints=stock.get_element_properties(model.hash,id=subsetting[0].id,properties=['referencedFeature'])['referencedFeature'].values
                if len(endpoints)!=1 or role not in ('theCause','theEffect'):raise ValueError('missing semantic role or target')
                roles[role]=canonical(endpoints[0].id)
                facts.append({'connector':ident,'end':end.id,'role':role,'endpoint':endpoints[0].id})
            edge=[roles['theCause'],roles['theEffect']]
            if set(edge)<=nodes:edges.append(edge)
            else:omitted.append(ident)
        results[name]={'nodes':sorted(nodes),'edges':sorted(edges),'omittedConnectors':omitted,'facts':facts}
os.environ['OPENSYSML_BINARY']=str(args.fork_service.resolve())
with opensysml.connect() as fork:
    model=fork.parse_sources([(str(p),p.read_text()) for p in paths[:1]],strict=True)
    for name,record in results.items():
        drawing=model.render_view(name)
        names={node.id:node.name for node in drawing.nodes if not node.parent}
        ids={row['qualifiedName']:row['@id'] for row in rows if row.get('qualifiedName')}
        expected_nodes=sorted(ids[name] for name in names.values())
        expected_edges=sorted([[ids[names[edge.from_id]],ids[names[edge.to_id]]] for edge in drawing.edges])
        assert record['nodes']==expected_nodes,(name,record['nodes'],expected_nodes)
        assert record['edges']==expected_edges,(name,record['edges'],expected_edges)
        record['forkNodeAndEdgeParity']=True
(args.output/'comparison.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({name:{k:v for k,v in data.items() if k!='facts'} for name,data in results.items()},indent=2))
