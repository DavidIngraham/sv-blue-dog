/** Qualitative fault-tree presentation over public native facts; no SysML parser. */
export class FaultTreeError extends Error { constructor(message){super(message);this.name='FaultTreeError';} }
const kinds=new Map([['FailureAnalysis::BasicEvent','basic event'],['FailureAnalysis::HouseEvent','house event'],['FailureAnalysis::UndevelopedEvent','undeveloped event']]);
const causalRoles=new Map([['CausationConnections::Causation::theCause','cause'],['CausationConnections::Causation::theEffect','effect']]);
const label=element=>element.qualifiedName||element.id;
class Facts {
 constructor(rpc,referenceFlags){this.rpc=rpc;this.referenceFlags=referenceFlags;this.identities=new Map();this.properties=new Map();this.symbols=new Map();this.closures=new Map();}
 async read(reference,names=[],byName=false){
  const key=reference.id??reference,values=this.properties.get(key)??new Map();
  this.properties.set(key,values);
  const missing=names.filter(name=>!values.has(name));
  if(missing.length||!this.identities.has(key)){
   const result=await this.rpc('properties',{identity:key,properties:missing.length?missing:['qualifiedName'],byName});
   if(result.excludedDocuments?.length)throw new FaultTreeError('Native property reader excluded source documents');
   const element=result.element;
   if(!element?.id||!element.metaclass)throw new FaultTreeError('Unknown native element: '+key);
   this.identities.set(key,element);this.identities.set(element.id,element);
   for(const [name,value] of Object.entries(result.properties))values.set(name,value);
   this.properties.set(element.id,values);
  }
  return {element:this.identities.get(key),properties:values};
 }
 async identity(reference,byName=false){return (await this.read(reference,[],byName)).element;}
 async values(reference,name,optional=false){
  const {element,properties}=await this.read(reference,[name]),value=properties.get(name);
  if(!value?.supported){if(optional)return null;throw new FaultTreeError(`Native interface cannot answer ${element.metaclass}::${name} for ${label(element)}`);}
  return value.values;
 }
 async one(reference,name,optional=false){
  const values=await this.values(reference,name,optional);
  if(values===null)return null;
  if(values.length>1||(!values.length&&!optional))throw new FaultTreeError(label(await this.identity(reference))+' requires exactly one '+name);
  return values[0]??null;
 }
 async symbol(reference){
  const element=await this.identity(reference);
  if(!this.symbols.has(element.id)){
   const symbol=await this.rpc('symbol',{identity:element.id});
   if(!symbol?.id)throw new FaultTreeError('Native symbol is unavailable: '+label(element));
   this.symbols.set(element.id,symbol);
  }
  return this.symbols.get(element.id);
 }
 async types(reference){
  const element=await this.identity(reference);
  if(this.closures.has(element.id))return this.closures.get(element.id);
  const found=new Map(),pending=[element];
  while(pending.length){
   const current=await this.identity(pending.pop());if(found.has(current.id))continue;
   found.set(current.id,current);
   if(found.size>10000)throw new FaultTreeError('Native specialization closure exceeds the presentation bound');
   const symbol=await this.symbol(current);
   pending.push(...(symbol.specializations??[]).filter(Boolean),...(symbol.types??[]));
  }
  const closure=[...found.values()];this.closures.set(element.id,closure);return closure;
 }
 async hasType(reference,name){return (await this.types(reference)).some(type=>type.qualifiedName===name);}
 async kind(reference){
  const names=new Set((await this.types(reference)).map(type=>type.qualifiedName));
  if(names.has('FailureAnalysis::AndGate')&&names.has('FailureAnalysis::OrGate'))throw new FaultTreeError(label(await this.identity(reference))+' has conflicting AND/OR gate types');
  if(names.has('FailureAnalysis::AndGate'))return 'AND';if(names.has('FailureAnalysis::OrGate'))return 'OR';
  if(names.has('FailureAnalysis::Gate'))throw new FaultTreeError(label(await this.identity(reference))+' has no supported AND/OR gate type');
  const leaves=[...kinds].filter(([name])=>names.has(name));
  if(leaves.length>1)throw new FaultTreeError(label(await this.identity(reference))+' has ambiguous event categories');
  return leaves[0]?.[1]??(names.has('FailureAnalysis::Event')?'event':'');
 }
 async binding(reference){
  const memberships=await this.values(reference,'ownedMembership'),values=[];
  for(const membership of memberships)if(membership.metaclass==='FeatureValue')values.push(await this.one(membership,'memberElement'));
  if(values.length!==1)throw new FaultTreeError(label(await this.identity(reference))+' requires one statically bound event expression');
  return values[0];
 }
 async staticEvents(reference,depth=0){
  if(depth>128)throw new FaultTreeError('Gate expression exceeds the presentation bound');
  const expression=await this.identity(reference);
  if(expression.metaclass==='FeatureReferenceExpression')return [await this.one(expression,'referent')];
  if(expression.metaclass==='OperatorExpression'&&await this.one(expression,'operator')===','){
   const result=[];for(const operand of await this.values(expression,'operand'))result.push(...await this.staticEvents(operand,depth+1));return result;
  }
  throw new FaultTreeError(label(expression)+' requires static event references, not '+expression.metaclass);
 }
 async canonical(reference){
  let current=await this.identity(reference);const seen=new Set();
  while(true){
   if(seen.has(current.id))throw new FaultTreeError('Cyclic event alias: '+label(current));seen.add(current.id);
   if(!await this.kind(current))throw new FaultTreeError('Alias target is not a failure event: '+label(current));
   if(!Object.hasOwn(this.referenceFlags,current.qualifiedName))throw new FaultTreeError('Native declaration-prefix origin is unavailable: '+label(current));
   if(!this.referenceFlags[current.qualifiedName])return current;
   const expression=await this.binding(current);
   if(expression.metaclass!=='FeatureReferenceExpression')throw new FaultTreeError(label(current)+' requires a single statically bound event reference');
   const targets=await this.staticEvents(expression);
   if(targets.length!==1)throw new FaultTreeError('Ambiguous event alias: '+label(current));
   current=await this.identity(targets[0]);
  }
 }
 async members(reference){
  const element=await this.identity(reference),namespace=['Package','Namespace','Type','Classifier','Class','Behavior','Function','Feature'].includes(element.metaclass)||/Definition$|Usage$|Expression$/.test(element.metaclass);
  return namespace?await this.values(element,'ownedMember'):[];
 }
 async noFilters(view){
  for(const base of await this.types(view))if(['ViewUsage','ViewDefinition'].includes(base.metaclass)){
   if(base.id!==view.id&&(await this.values(base,'ownedImport')).some(item=>['MembershipExpose','NamespaceExpose'].includes(item.metaclass)))throw new FaultTreeError('Inherited exposures require a native selection interface: '+label(base));
   if((await this.values(base,'ownedMembership')).some(member=>member.metaclass==='ElementFilterMembership'))throw new FaultTreeError('Filtered failure views require a native selection interface: '+label(base));
  }
 }
 async selected(view){
  await this.noFilters(view);const selected=[],ancestors=new Set();let owner=await this.one(view,'owningNamespace',true);
  while(owner&&!ancestors.has(owner.id)){ancestors.add(owner.id);owner=await this.one(owner,'owningNamespace',true);}
  for(const exposure of await this.values(view,'ownedImport')){
   if(exposure.metaclass==='MembershipExpose')selected.push(await this.one(await this.one(exposure,'importedMembership'),'memberElement'));
   else if(exposure.metaclass==='NamespaceExpose'){
    const namespace=await this.one(exposure,'importedNamespace');
    for(const imported of await this.values(namespace,'ownedImport'))if(await this.one(imported,'visibility')!=='private')throw new FaultTreeError('Public namespace re-exports need a native selection interface: '+label(namespace));
    for(const membership of await this.values(namespace,'ownedMembership')){
     const visibility=await this.one(membership,'visibility');
     if(['public','default'].includes(visibility)||ancestors.has(namespace.id))selected.push(await this.one(membership,'memberElement'));
     else if(visibility!=='private')throw new FaultTreeError('Unsupported protected exposure: '+label(membership));
    }
   }else if(!['MembershipImport','NamespaceImport'].includes(exposure.metaclass))throw new FaultTreeError('Unsupported exposure: '+label(exposure));
  }
  return selected;
 }
 async causalEndpoints(connector){
  const ends=await this.values(connector,'connectorEnd');
  if(ends.length!==2)throw new FaultTreeError(label(connector)+' must connect one cause and one effect');
  const roles=new Map();
  for(const end of ends){
   const meanings=new Set(),pending=[end],visited=new Set();
   while(pending.length){
    const reference=pending.pop();
    if(causalRoles.has(reference.qualifiedName)){meanings.add(causalRoles.get(reference.qualifiedName));continue;}
    const current=await this.identity(reference);if(visited.has(current.id))continue;visited.add(current.id);
    if(causalRoles.has(current.qualifiedName)){meanings.add(causalRoles.get(current.qualifiedName));continue;}
    for(const redefinition of await this.values(current,'ownedRedefinition'))pending.push(await this.one(redefinition,'redefinedFeature'));
   }
   // Shorthand connector ends are projected native members. Resolve their qualified
   // name through the native namespace API to recover the inherited end identity.
   if(!meanings.size&&end.qualifiedName){
    const resolved=await this.identity(end.qualifiedName,true);
    if(causalRoles.has(resolved.qualifiedName))meanings.add(causalRoles.get(resolved.qualifiedName));
   }
   if(meanings.size!==1)throw new FaultTreeError('Ambiguous causal end role: '+label(end));
   const role=[...meanings][0];if(roles.has(role))throw new FaultTreeError('Duplicate causal end role: '+label(connector));
   const subsets=await this.values(end,'ownedReferenceSubsetting');
   if(subsets.length!==1)throw new FaultTreeError('Missing or ambiguous native endpoint: '+label(end));
   roles.set(role,await this.one(subsets[0],'referencedFeature'));
  }
  if(roles.size!==2||!roles.has('cause')||!roles.has('effect'))throw new FaultTreeError('Missing cause/effect role: '+label(connector));
  return [roles.get('cause'),roles.get('effect')];
 }
}

export async function renderFaultTree(rpc,viewName,referenceFlags){
 const facts=new Facts(rpc,referenceFlags),view=await facts.identity(viewName,true);
 if(view.metaclass!=='ViewUsage'||!await facts.hasType(view,'FailureAnalysisDiagrams::FaultTreeView'))throw new FaultTreeError('A failure tree requires a source-authored portable FaultTreeView usage');
 const drawing={view:view.qualifiedName,semanticId:view.id,kind:'fault-tree',nodes:[],edges:[],notices:[]},nodes=new Map(),connectors=[],seen=new Set();
 async function collect(reference,depth=0){
  if(depth>128)throw new FaultTreeError('Exposed nesting exceeds the presentation bound');
  const current=await facts.identity(reference);
  if(seen.has(current.id)||await facts.one(current,'isLibraryElement'))return;seen.add(current.id);
  if(seen.size>10000)throw new FaultTreeError('Exposed failure scope exceeds the presentation bound');
  if(current.metaclass.endsWith('Usage')){
   if(await facts.hasType(current,'FailureAnalysis::Gate::inputs'))return;
   const kind=await facts.kind(current);
   if(kind){const target=await facts.canonical(current);if(target.id!==current.id){await collect(target);return;}}
   for(const member of (await facts.symbol(current)).members??[]){
    if(member.inherited&&!await facts.hasType(member.id,'FailureAnalysis::Gate::inputs')&&(await facts.kind(member.id)||await facts.hasType(member.id,'CausationConnections::Causation')))throw new FaultTreeError(label(current)+' inherits failure members; expose or redeclare their declarations');
   }
   if(await facts.hasType(current,'CausationConnections::Causation')){connectors.push(current);return;}
   if(await facts.hasType(current,'CausationConnections::Multicausation'))throw new FaultTreeError(label(current)+' requires binary Causation connections');
   if(kind){
    const text=await facts.one(current,'declaredShortName',true)||await facts.one(current,'declaredName',true)||current.qualifiedName;
    const node={id:current.id,semanticId:current.id,name:current.qualifiedName,kind,text,detail:''};nodes.set(current.id,node);drawing.nodes.push(node);
   }
  }
  for(const member of await facts.members(current))await collect(member,depth+1);
 }
 for(const selected of await facts.selected(view))await collect(selected);
 const gateInputs=new Map();
 for(const node of drawing.nodes)if(['AND','OR'].includes(node.kind)){
  const candidates=[];for(const member of (await facts.symbol(node.id)).members??[])if(await facts.hasType(member.id,'FailureAnalysis::Gate::inputs'))candidates.push(member);
  if(candidates.length!==1)throw new FaultTreeError(node.name+' has no unique executable gate-input binding');
  const inputs=[];for(const value of await facts.staticEvents(await facts.binding(candidates[0].id)))inputs.push(await facts.canonical(value));
  if(!inputs.length)throw new FaultTreeError(node.name+' has no bound gate inputs');
  gateInputs.set(node.id,new Set(inputs.map(input=>input.id)));
  if(inputs.some(input=>!nodes.has(input.id)))node.detail='partial: one or more gate inputs are outside this view';
 }
 const connected=new Map();
 for(const connector of connectors){
  let [cause,effect]=await facts.causalEndpoints(connector);
  if(await facts.kind(cause))cause=await facts.canonical(cause);if(await facts.kind(effect))effect=await facts.canonical(effect);
  if(!nodes.has(cause.id)||!nodes.has(effect.id)){drawing.notices.push(label(connector)+' has an endpoint outside the exposed failure events; no edge is drawn');continue;}
  if(gateInputs.has(effect.id)&&!gateInputs.get(effect.id).has(cause.id))throw new FaultTreeError(label(connector)+' connects a cause absent from executable gate inputs');
  const pair=JSON.stringify([cause.id,effect.id]);if(connected.has(pair))throw new FaultTreeError('Duplicate causal input: '+label(connector));connected.set(pair,connector.id);
  drawing.edges.push({id:connector.id,semanticId:connector.id,from:cause.id,to:effect.id,kind:'connection'});
 }
 for(const node of drawing.nodes){
  if([...(gateInputs.get(node.id)??[])].some(input=>nodes.has(input)&&!connected.has(JSON.stringify([input,node.id]))))node.detail='partial: one or more gate input connections are outside this view';
  if(node.detail)drawing.notices.push(node.name+': '+node.detail);
 }
 const adjacency=new Map(drawing.nodes.map(node=>[node.id,[]])),active=new Set(),finished=new Set();
 for(const edge of drawing.edges)adjacency.get(edge.from).push(edge.to);
 function visit(id,depth=0){if(depth>512)throw new FaultTreeError("Causal depth exceeds the presentation bound");if(active.has(id))throw new FaultTreeError('Causal cycle at '+nodes.get(id).name);if(finished.has(id))return;active.add(id);for(const target of adjacency.get(id))visit(target,depth+1);active.delete(id);finished.add(id);}
 for(const node of drawing.nodes)visit(node.id);
 return drawing;
}

const escape=value=>String(value).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll("'",'&#x27;').replaceAll('\n',' ');
export function mermaid(drawing,direction='BT'){
 if(!['BT','TB','LR','RL'].includes(direction))throw new FaultTreeError('Unsupported fault-tree direction');
 const ids=new Map(drawing.nodes.map((node,i)=>[node.id,'n'+i])),gates=new Set(drawing.nodes.filter(node=>['AND','OR'].includes(node.kind)).map(node=>node.id)),lines=['flowchart '+direction];
 for(const node of drawing.nodes){
  const id=ids.get(node.id),title=escape(node.text||node.name.split('::').at(-1))+(node.detail?'<br/>[partial view]':'');
  lines.push('  %% source-node '+id+' '+JSON.stringify(node.id),`  ${id}["${title}"]`);
  if(gates.has(node.id)){
   const path=node.kind==='AND'?'M 10 54 L 10 28 A 22 22 0 0 1 54 28 L 54 54 Z':'M 10 54 Q 14 20 32 6 Q 50 20 54 54 Q 32 43 10 54 Z';
   const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><path d="${path}" fill="white" stroke="black" stroke-width="2"/></svg>`;
   lines.push(`  ${id}_gate@{ img: "data:image/svg+xml;base64,${btoa(svg)}", label: "${node.kind}", pos: "b", h: 56, constraint: "on" }`,`  style ${id}_gate fill:transparent,stroke:none`,`  ${id}_gate --> ${id}`);
  }
 }
 for(const edge of drawing.edges)lines.push(`  ${ids.get(edge.from)} --> ${ids.get(edge.to)}${gates.has(edge.to)?'_gate':''}`);
 return lines.join('\n')+'\n';
}
