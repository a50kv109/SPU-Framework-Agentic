import type {
  DomainDescriptor,
  PrimitiveDescriptor,
  StructuralModelDescriptor,
} from '../types/spu';

interface RegistryViewProps {
  domains: DomainDescriptor[];
  structuralModels: StructuralModelDescriptor[];
  primitives: PrimitiveDescriptor[];
  selectedPrimitiveId: string;
  onSelectPrimitive: (primitiveId: string) => void;
}

export function RegistryView({
  domains,
  structuralModels,
  primitives,
  selectedPrimitiveId,
  onSelectPrimitive,
}: RegistryViewProps) {
  return (
    <div className="space-y-6">
      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <h2 className="text-base font-semibold text-slate-900">
            SPU Domain Frameworks ({domains.length})
          </h2>
          <p className="text-xs text-slate-500">
            Independent domain packages registered onto domain-neutral SPU Core 0.2.0
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-slate-200">
          {domains.map((dom) => (
            <div key={dom.domain_id} className="p-4 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-900">{dom.domain_name}</span>
                <span className="font-mono text-slate-500">v{dom.version}</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">{dom.description}</p>
              <div className="font-mono text-[11px] text-slate-500">
                Structures: {dom.primary_structure_types.join(', ')}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">
            Structural Model Registry ({structuralModels.length})
          </h3>
          <p className="text-xs text-slate-500">
            Pluggable structural adapters declaring supported representations and validation capabilities
          </p>
        </div>
        <div className="divide-y divide-slate-100">
          {structuralModels.map((mod) => (
            <div key={mod.model_id} className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2 text-xs">
                  <span className="font-mono font-semibold text-slate-900">{mod.model_id}</span>
                  <span aria-hidden="true" className="text-slate-300">·</span>
                  <span className="font-mono text-slate-500">v{mod.model_version}</span>
                </div>
                <p className="text-xs text-slate-600">{mod.description}</p>
              </div>
              <div className="text-xs font-mono text-slate-600 shrink-0 space-y-1 md:text-right">
                <div>Types: {mod.supported_structure_types.join(', ')}</div>
                <div>Capabilities: {mod.capabilities.join(', ') || 'none'}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">
            Primitive Registry ({primitives.length})
          </h3>
          <p className="text-xs text-slate-500">
            Registered ACP 2.0 computation blocks; compatibility is verified against the active StructureModel before execution
          </p>
        </div>
        <div className="divide-y divide-slate-100">
          {primitives.map((prim) => {
            const isActive = prim.primitive_id === selectedPrimitiveId;
            return (
              <div
                key={prim.primitive_id}
                className={`p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4 ${
                  isActive ? 'bg-sky-50/50' : ''
                }`}
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="font-mono font-semibold text-slate-900">
                      {prim.primitive_id}
                    </span>
                    <span aria-hidden="true" className="text-slate-300">·</span>
                    <span className="font-mono text-slate-500">v{prim.primitive_version}</span>
                    <span aria-hidden="true" className="text-slate-300">·</span>
                    <span className="text-slate-600">Domain: {prim.domain_id}</span>
                    <span aria-hidden="true" className="text-slate-300">·</span>
                    <span className="font-mono text-slate-600">{prim.block_spec.kind}</span>
                  </div>
                  <p className="text-xs text-slate-600">{prim.description}</p>
                  <div className="font-mono text-[11px] text-slate-500">
                    Structures: {prim.supported_structure_types.join(', ')} · ACP Contract v{prim.acp_contract_version}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => onSelectPrimitive(prim.primitive_id)}
                  className={`rounded px-3.5 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                    isActive
                      ? 'bg-sky-600 text-white'
                      : 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {isActive ? 'Active Primitive' : 'Select Primitive'}
                </button>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
