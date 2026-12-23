import { useRef, useState } from 'react';
import { Plus, Trash2, Upload, Download } from 'lucide-react';
import type {
  ConstraintSpec,
  ParameterSpec,
  SpuExampleScenario,
  StructureElement,
  StructureModel,
  StructureRelationship,
  StructureType,
} from '../types/spu';

interface StructureEditorProps {
  structure: StructureModel;
  parameters: ParameterSpec[];
  constraints: ConstraintSpec[];
  examples: SpuExampleScenario[];
  selectedId: string | null;
  onChangeStructure: (next: StructureModel) => void;
  onChangeParameters: (next: ParameterSpec[]) => void;
  onChangeConstraints: (next: ConstraintSpec[]) => void;
  onSelectElement: (id: string | null) => void;
  onLoadScenario: (scenario: SpuExampleScenario) => void;
  onImportError: (msg: string) => void;
}

const STRUCTURE_TYPES: StructureType[] = [
  'directed_graph',
  'dag',
  'entity_relation',
  'generic_structure',
  'workflow_graph',
];

export function StructureEditor({
  structure,
  parameters,
  constraints,
  examples,
  selectedId,
  onChangeStructure,
  onChangeParameters,
  onChangeConstraints,
  onSelectElement,
  onLoadScenario,
  onImportError,
}: StructureEditorProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [activeTab, setActiveTab] = useState<'elements' | 'relationships' | 'parameters' | 'constraints'>('elements');

  const [newElId, setNewElId] = useState('');
  const [newElKind, setNewElKind] = useState('element');
  const [newElLabel, setNewElLabel] = useState('');
  const [newElAttrs, setNewElAttrs] = useState('{}');

  const [newRelId, setNewRelId] = useState('');
  const [newRelKind, setNewRelKind] = useState('precedes');
  const [newRelSrc, setNewRelSrc] = useState('');
  const [newRelTgt, setNewRelTgt] = useState('');

  const [newParamName, setNewParamName] = useState('');
  const [newParamType, setNewParamType] = useState<ParameterSpec['data_type']>('string');
  const [newParamValue, setNewParamValue] = useState('');
  const [newParamUnit, setNewParamUnit] = useState('');

  const [newConstraintId, setNewConstraintId] = useState('');
  const [newConstraintKind, setNewConstraintKind] = useState('connectivity');
  const [newConstraintTargets, setNewConstraintTargets] = useState('');

  const handleUpdateElement = (idx: number, patch: Partial<StructureElement>) => {
    const next = structure.elements.map((el, i) => (i === idx ? { ...el, ...patch } : el));
    onChangeStructure({ ...structure, elements: next });
  };

  const handleDeleteElement = (idx: number) => {
    const targetId = structure.elements[idx]?.id;
    onChangeStructure({
      ...structure,
      elements: structure.elements.filter((_, i) => i !== idx),
      relationships: structure.relationships.filter(
        (r) => r.source_id !== targetId && r.target_id !== targetId
      ),
    });
    if (selectedId === targetId) onSelectElement(null);
  };

  const handleAddElement = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newElId.trim()) return;
    let parsedAttrs: Record<string, unknown> = {};
    try {
      const parsed = JSON.parse(newElAttrs || '{}');
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
        parsedAttrs = parsed;
      }
    } catch {
      onImportError('Element attributes must be a valid JSON object.');
      return;
    }
    onChangeStructure({
      ...structure,
      elements: [
        ...structure.elements,
        {
          id: newElId.trim(),
          kind: newElKind.trim() || 'element',
          label: newElLabel.trim() || newElId.trim(),
          attributes: parsedAttrs,
        },
      ],
    });
    setNewElId('');
    setNewElLabel('');
    setNewElAttrs('{}');
  };

  const handleAddRelationship = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRelSrc.trim() || !newRelTgt.trim()) return;
    const rid = newRelId.trim() || `R${structure.relationships.length + 1}`;
    onChangeStructure({
      ...structure,
      relationships: [
        ...structure.relationships,
        {
          id: rid,
          kind: newRelKind.trim() || 'relation',
          source_id: newRelSrc.trim(),
          target_id: newRelTgt.trim(),
          attributes: {},
        },
      ],
    });
    setNewRelId('');
    setNewRelSrc('');
    setNewRelTgt('');
  };

  const handleDeleteRelationship = (idx: number) => {
    onChangeStructure({
      ...structure,
      relationships: structure.relationships.filter((_, i) => i !== idx),
    });
  };

  const handleAddParameter = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newParamName.trim()) return;
    let val: unknown = newParamValue;
    if (newParamType === 'number') val = Number(newParamValue || 0);
    else if (newParamType === 'integer') val = parseInt(newParamValue || '0', 10);
    else if (newParamType === 'boolean') val = newParamValue.toLowerCase() === 'true';
    else if (newParamType === 'object' || newParamType === 'array') {
      try {
        val = JSON.parse(newParamValue || (newParamType === 'array' ? '[]' : '{}'));
      } catch {
        onImportError('Parameter value must be valid JSON for object/array type.');
        return;
      }
    }

    onChangeParameters([
      ...parameters,
      {
        name: newParamName.trim(),
        value: val,
        data_type: newParamType,
        unit: newParamUnit.trim() || null,
      },
    ]);
    setNewParamName('');
    setNewParamValue('');
    setNewParamUnit('');
  };

  const handleAddConstraint = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newConstraintId.trim()) return;
    const targets = newConstraintTargets
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    onChangeConstraints([
      ...constraints,
      {
        constraint_id: newConstraintId.trim(),
        kind: newConstraintKind.trim() || 'constraint',
        target_ids: targets,
        expression: {},
        severity: 'ERROR',
      },
    ]);
    setNewConstraintId('');
    setNewConstraintTargets('');
  };

  const handleExport = () => {
    const bundle = { structure, parameters, constraints };
    const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${(structure.structure_id || 'spu-task').toLowerCase()}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text());
      if (parsed?.structure && Array.isArray(parsed.structure.elements)) {
        onChangeStructure(parsed.structure);
        if (Array.isArray(parsed.parameters)) onChangeParameters(parsed.parameters);
        if (Array.isArray(parsed.constraints)) onChangeConstraints(parsed.constraints);
      } else if (Array.isArray(parsed?.activities)) {
        // Support importing legacy CPM JSON directly into SPU StructureModel
        const rels: StructureRelationship[] = [];
        let ri = 1;
        for (const a of parsed.activities) {
          for (const p of a.predecessors || []) {
            rels.push({
              id: `R${ri++}`,
              kind: 'precedes',
              source_id: String(p),
              target_id: String(a.id),
              attributes: {},
            });
          }
        }
        onChangeStructure({
          structure_id: String(parsed.project_id ?? 'IMPORTED-CPM'),
          structure_type: 'directed_graph',
          schema_version: '0.2.0',
          elements: parsed.activities.map((a: Record<string, unknown>) => ({
            id: String(a.id ?? ''),
            kind: 'activity',
            label: String(a.name ?? a.id ?? ''),
            attributes: { duration: Number(a.duration ?? 0) },
          })),
          relationships: rels,
          metadata: { unit: String(parsed.unit ?? 'day') },
        });
        onChangeParameters([
          { name: 'unit', value: String(parsed.unit ?? 'day'), data_type: 'string', unit: null },
        ]);
      } else {
        onImportError('Imported JSON must represent an SPU task bundle or CPM network.');
      }
    } catch {
      onImportError('Unable to parse imported JSON.');
    }
  };

  return (
    <div className="flex flex-col border border-slate-200 bg-white rounded-lg overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-4 py-3 bg-slate-50/70">
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="spu-preset-select" className="text-xs font-medium text-slate-600">
            Example:
          </label>
          <select
            id="spu-preset-select"
            defaultValue=""
            onChange={(e) => {
              const found = examples.find((ex) => ex.key === e.target.value);
              if (found) onLoadScenario(found);
            }}
            className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-sky-600 focus:outline-none"
          >
            <option value="" disabled>
              Load SPU domain scenario…
            </option>
            {examples.map((ex) => (
              <option key={ex.key} value={ex.key}>
                {ex.title}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".json,application/json"
            onChange={handleImport}
            className="hidden"
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition-colors whitespace-nowrap shrink-0"
          >
            <Upload className="h-3.5 w-3.5" />
            Import
          </button>
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition-colors whitespace-nowrap shrink-0"
          >
            <Download className="h-3.5 w-3.5" />
            Export
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 border-b border-slate-200 px-4 py-3 bg-white">
        <div>
          <label htmlFor="struct-id-input" className="block text-xs font-medium text-slate-600 mb-1">
            Structure ID
          </label>
          <input
            id="struct-id-input"
            type="text"
            value={structure.structure_id}
            onChange={(e) => onChangeStructure({ ...structure, structure_id: e.target.value })}
            className="w-full rounded border border-slate-300 px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-sky-600 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="struct-type-select" className="block text-xs font-medium text-slate-600 mb-1">
            Structure Type
          </label>
          <select
            id="struct-type-select"
            value={structure.structure_type}
            onChange={(e) =>
              onChangeStructure({ ...structure, structure_type: e.target.value as StructureType })
            }
            className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-sky-600 focus:outline-none"
          >
            {STRUCTURE_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex items-center gap-1 border-b border-slate-200 bg-slate-50/50 px-3 py-2 overflow-x-auto">
        {(
          [
            ['elements', `Elements (${structure.elements.length})`],
            ['relationships', `Relationships (${structure.relationships.length})`],
            ['parameters', `Parameters (${parameters.length})`],
            ['constraints', `Constraints (${constraints.length})`],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveTab(key)}
            className={`rounded px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
              activeTab === key
                ? 'bg-white text-slate-900 shadow-xs border border-slate-200'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'elements' && (
        <div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-600 font-medium">
                  <th className="px-3 py-2">ID</th>
                  <th className="px-3 py-2">Kind</th>
                  <th className="px-3 py-2">Label</th>
                  <th className="px-3 py-2">Attributes (JSON)</th>
                  <th className="px-3 py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {structure.elements.map((el, idx) => (
                  <tr
                    key={idx}
                    onClick={() => onSelectElement(el.id)}
                    className={selectedId === el.id ? 'bg-sky-50/70' : 'hover:bg-slate-50/70'}
                  >
                    <td className="px-3 py-2">
                      <input
                        type="text"
                        value={el.id}
                        onChange={(e) => handleUpdateElement(idx, { id: e.target.value })}
                        className="w-16 rounded border border-slate-200 px-2 py-1 font-mono text-xs font-semibold text-slate-900"
                      />
                    </td>
                    <td className="px-3 py-2">
                      <input
                        type="text"
                        value={el.kind}
                        onChange={(e) => handleUpdateElement(idx, { kind: e.target.value })}
                        className="w-24 rounded border border-slate-200 px-2 py-1 font-mono text-xs text-slate-700"
                      />
                    </td>
                    <td className="px-3 py-2">
                      <input
                        type="text"
                        value={el.label}
                        onChange={(e) => handleUpdateElement(idx, { label: e.target.value })}
                        className="w-full min-w-[120px] rounded border border-slate-200 px-2 py-1 text-xs text-slate-900"
                      />
                    </td>
                    <td className="px-3 py-2">
                      <input
                        type="text"
                        defaultValue={JSON.stringify(el.attributes)}
                        key={`${idx}-${JSON.stringify(el.attributes)}`}
                        onBlur={(e) => {
                          try {
                            const parsed = JSON.parse(e.target.value || '{}');
                            if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
                              handleUpdateElement(idx, { attributes: parsed });
                            }
                          } catch {
                            onImportError(`Invalid JSON attributes on element ${el.id}`);
                          }
                        }}
                        className="w-full min-w-[130px] rounded border border-slate-200 px-2 py-1 font-mono text-[11px] text-slate-700"
                      />
                    </td>
                    <td className="px-3 py-2 text-right">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteElement(idx);
                        }}
                        className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                        aria-label={`Delete element ${el.id}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <form
            onSubmit={handleAddElement}
            className="grid grid-cols-1 sm:grid-cols-[80px_96px_1fr_1fr_auto] gap-2 border-t border-slate-200 bg-slate-50/60 px-3 py-3"
          >
            <input
              type="text"
              value={newElId}
              onChange={(e) => setNewElId(e.target.value)}
              placeholder="ID"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newElKind}
              onChange={(e) => setNewElKind(e.target.value)}
              placeholder="Kind"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newElLabel}
              onChange={(e) => setNewElLabel(e.target.value)}
              placeholder="Label"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
            />
            <input
              type="text"
              value={newElAttrs}
              onChange={(e) => setNewElAttrs(e.target.value)}
              placeholder='{"duration": 3}'
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <button
              type="submit"
              disabled={!newElId.trim()}
              className="inline-flex items-center justify-center gap-1 rounded bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-40 whitespace-nowrap shrink-0"
            >
              <Plus className="h-3.5 w-3.5" />
              Add
            </button>
          </form>
        </div>
      )}

      {activeTab === 'relationships' && (
        <div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-600 font-medium">
                  <th className="px-3 py-2">Rel ID</th>
                  <th className="px-3 py-2">Kind</th>
                  <th className="px-3 py-2">Source</th>
                  <th className="px-3 py-2">Target</th>
                  <th className="px-3 py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {structure.relationships.map((rel, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/70">
                    <td className="px-3 py-2 font-mono font-medium text-slate-900">{rel.id}</td>
                    <td className="px-3 py-2 font-mono text-slate-700">{rel.kind}</td>
                    <td className="px-3 py-2 font-mono text-slate-900">{rel.source_id}</td>
                    <td className="px-3 py-2 font-mono text-slate-900">{rel.target_id}</td>
                    <td className="px-3 py-2 text-right">
                      <button
                        type="button"
                        onClick={() => handleDeleteRelationship(idx)}
                        className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                        aria-label={`Delete relationship ${rel.id}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <form
            onSubmit={handleAddRelationship}
            className="grid grid-cols-1 sm:grid-cols-[80px_110px_1fr_1fr_auto] gap-2 border-t border-slate-200 bg-slate-50/60 px-3 py-3"
          >
            <input
              type="text"
              value={newRelId}
              onChange={(e) => setNewRelId(e.target.value)}
              placeholder="R#"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newRelKind}
              onChange={(e) => setNewRelKind(e.target.value)}
              placeholder="precedes"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newRelSrc}
              onChange={(e) => setNewRelSrc(e.target.value)}
              placeholder="Source ID"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newRelTgt}
              onChange={(e) => setNewRelTgt(e.target.value)}
              placeholder="Target ID"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <button
              type="submit"
              disabled={!newRelSrc.trim() || !newRelTgt.trim()}
              className="inline-flex items-center justify-center gap-1 rounded bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-40 whitespace-nowrap shrink-0"
            >
              <Plus className="h-3.5 w-3.5" />
              Add
            </button>
          </form>
        </div>
      )}

      {activeTab === 'parameters' && (
        <div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-600 font-medium">
                  <th className="px-3 py-2">Name</th>
                  <th className="px-3 py-2">Type</th>
                  <th className="px-3 py-2">Value</th>
                  <th className="px-3 py-2">Unit</th>
                  <th className="px-3 py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {parameters.map((p, idx) => (
                  <tr key={idx}>
                    <td className="px-3 py-2 font-mono font-semibold text-slate-900">{p.name}</td>
                    <td className="px-3 py-2 font-mono text-slate-600">{p.data_type}</td>
                    <td className="px-3 py-2 font-mono text-slate-900">{JSON.stringify(p.value)}</td>
                    <td className="px-3 py-2 text-slate-600">{p.unit ?? '—'}</td>
                    <td className="px-3 py-2 text-right">
                      <button
                        type="button"
                        onClick={() => onChangeParameters(parameters.filter((_, i) => i !== idx))}
                        className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                        aria-label={`Delete parameter ${p.name}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <form
            onSubmit={handleAddParameter}
            className="grid grid-cols-1 sm:grid-cols-[1fr_96px_1fr_80px_auto] gap-2 border-t border-slate-200 bg-slate-50/60 px-3 py-3"
          >
            <input
              type="text"
              value={newParamName}
              onChange={(e) => setNewParamName(e.target.value)}
              placeholder="Name"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <select
              value={newParamType}
              onChange={(e) => setNewParamType(e.target.value as ParameterSpec['data_type'])}
              className="rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
            >
              <option value="string">string</option>
              <option value="number">number</option>
              <option value="integer">integer</option>
              <option value="boolean">boolean</option>
            </select>
            <input
              type="text"
              value={newParamValue}
              onChange={(e) => setNewParamValue(e.target.value)}
              placeholder="Value"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newParamUnit}
              onChange={(e) => setNewParamUnit(e.target.value)}
              placeholder="Unit"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
            />
            <button
              type="submit"
              disabled={!newParamName.trim()}
              className="inline-flex items-center justify-center gap-1 rounded bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-40 whitespace-nowrap shrink-0"
            >
              <Plus className="h-3.5 w-3.5" />
              Add
            </button>
          </form>
        </div>
      )}

      {activeTab === 'constraints' && (
        <div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-600 font-medium">
                  <th className="px-3 py-2">Constraint ID</th>
                  <th className="px-3 py-2">Kind</th>
                  <th className="px-3 py-2">Targets</th>
                  <th className="px-3 py-2">Severity</th>
                  <th className="px-3 py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {constraints.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-3 py-4 text-center text-slate-500">
                      No structural constraints attached.
                    </td>
                  </tr>
                ) : (
                  constraints.map((c, idx) => (
                    <tr key={idx}>
                      <td className="px-3 py-2 font-mono font-semibold text-slate-900">
                        {c.constraint_id}
                      </td>
                      <td className="px-3 py-2 font-mono text-slate-700">{c.kind}</td>
                      <td className="px-3 py-2 font-mono text-slate-700">
                        {c.target_ids.join(', ') || '—'}
                      </td>
                      <td className="px-3 py-2 font-mono text-slate-600">{c.severity}</td>
                      <td className="px-3 py-2 text-right">
                        <button
                          type="button"
                          onClick={() => onChangeConstraints(constraints.filter((_, i) => i !== idx))}
                          className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                          aria-label={`Delete constraint ${c.constraint_id}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <form
            onSubmit={handleAddConstraint}
            className="grid grid-cols-1 sm:grid-cols-[1fr_1fr_1fr_auto] gap-2 border-t border-slate-200 bg-slate-50/60 px-3 py-3"
          >
            <input
              type="text"
              value={newConstraintId}
              onChange={(e) => setNewConstraintId(e.target.value)}
              placeholder="Constraint ID"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newConstraintKind}
              onChange={(e) => setNewConstraintKind(e.target.value)}
              placeholder="Kind"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <input
              type="text"
              value={newConstraintTargets}
              onChange={(e) => setNewConstraintTargets(e.target.value)}
              placeholder="Targets (A, B)"
              className="rounded border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
            />
            <button
              type="submit"
              disabled={!newConstraintId.trim()}
              className="inline-flex items-center justify-center gap-1 rounded bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-40 whitespace-nowrap shrink-0"
            >
              <Plus className="h-3.5 w-3.5" />
              Add
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
