import { useCallback, useEffect, useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Play, ShieldCheck } from 'lucide-react';
import type {
  ActivityScheduleRecord,
  ConstraintSpec,
  ParameterSpec,
  SpuExampleScenario,
  SpuExecutionResult,
  SpuPassportResponse,
  SpuValidationResponse,
  StructureModel,
} from './types/spu';
import { EngineeringReportView } from './components/EngineeringReportView';
import { ExecutionView } from './components/ExecutionView';
import { PassportView } from './components/PassportView';
import { RegistryView } from './components/RegistryView';
import { StatusReadout } from './components/StatusReadout';
import { StructureEditor } from './components/StructureEditor';
import { StructureGraph } from './components/StructureGraph';

type ActiveSection = 'workspace' | 'registry' | 'execution' | 'report' | 'passport';

const INITIAL_STRUCTURE: StructureModel = {
  structure_id: 'SPU-001',
  structure_type: 'directed_graph',
  schema_version: '0.2.0',
  elements: [
    { id: 'A', kind: 'activity', label: 'Подготовка заготовки', attributes: { duration: 3 } },
    { id: 'B', kind: 'activity', label: 'Обработка вала', attributes: { duration: 5 } },
    { id: 'C', kind: 'activity', label: 'Изготовление лопаток', attributes: { duration: 4 } },
    { id: 'D', kind: 'activity', label: 'Сборка', attributes: { duration: 2 } },
    { id: 'E', kind: 'activity', label: 'Контроль', attributes: { duration: 1 } },
  ],
  relationships: [
    { id: 'R1', kind: 'precedes', source_id: 'A', target_id: 'B', attributes: {} },
    { id: 'R2', kind: 'precedes', source_id: 'A', target_id: 'C', attributes: {} },
    { id: 'R3', kind: 'precedes', source_id: 'B', target_id: 'D', attributes: {} },
    { id: 'R4', kind: 'precedes', source_id: 'C', target_id: 'D', attributes: {} },
    { id: 'R5', kind: 'precedes', source_id: 'D', target_id: 'E', attributes: {} },
  ],
  metadata: { unit: 'day' },
};

const INITIAL_PARAMETERS: ParameterSpec[] = [
  { name: 'unit', value: 'day', data_type: 'string', unit: null },
];

const INITIAL_CONSTRAINTS: ConstraintSpec[] = [
  {
    constraint_id: 'C-FINISH-TO-START',
    kind: 'precedence_fs',
    target_ids: ['A', 'E'],
    expression: { type: 'acyclic_dag' },
    severity: 'ERROR',
  },
];

const DEFAULT_CPM_CONFIG: Record<string, unknown> = {
  allow_disconnected: true,
  float_tol: 1e-9,
  max_critical_paths: 64,
};

export default function App() {
  const [section, setSection] = useState<ActiveSection>('workspace');
  const [passport, setPassport] = useState<SpuPassportResponse | null>(null);
  const [examples, setExamples] = useState<SpuExampleScenario[]>([]);

  const [structure, setStructure] = useState<StructureModel>(INITIAL_STRUCTURE);
  const [parameters, setParameters] = useState<ParameterSpec[]>(INITIAL_PARAMETERS);
  const [constraints, setConstraints] = useState<ConstraintSpec[]>(INITIAL_CONSTRAINTS);
  const [structuralModelId, setStructuralModelId] = useState<string>('structural.dag');
  const [primitiveId, setPrimitiveId] = useState<string>('spu.cpm_schedule');
  const [config, setConfig] = useState<Record<string, unknown>>(DEFAULT_CPM_CONFIG);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [validationResult, setValidationResult] = useState<SpuValidationResponse | null>(null);
  const [executionResult, setExecutionResult] = useState<SpuExecutionResult | null>(null);
  const [executing, setExecuting] = useState(false);
  const [validating, setValidating] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const executePrimitive = useCallback(
    async (
      targetStructure: StructureModel,
      targetParams: ParameterSpec[],
      targetConstraints: ConstraintSpec[],
      targetModelId: string,
      targetPrimitiveId: string,
      targetConfig: Record<string, unknown>
    ) => {
      setExecuting(true);
      setApiError(null);
      setValidationResult(null);
      try {
        const res = await fetch('/api/spu/execute', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            structure: targetStructure,
            parameters: targetParams,
            constraints: targetConstraints,
            structural_model_id: targetModelId || null,
            primitive_id: targetPrimitiveId,
            config: targetConfig,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          setApiError(data.error ?? 'SPU execution failed');
        } else {
          setExecutionResult(data);
        }
      } catch (err) {
        setApiError(err instanceof Error ? err.message : 'Unable to reach SPU backend');
      } finally {
        setExecuting(false);
      }
    },
    []
  );

  const validateTask = async () => {
    setValidating(true);
    setApiError(null);
    try {
      const res = await fetch('/api/spu/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          structure,
          parameters,
          constraints,
          structural_model_id: structuralModelId || null,
          primitive_id: primitiveId,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setApiError(data.error ?? 'Validation request failed');
      } else {
        setValidationResult(data);
      }
    } catch (err) {
      setApiError(err instanceof Error ? err.message : 'Unable to reach SPU validation endpoint');
    } finally {
      setValidating(false);
    }
  };

  useEffect(() => {
    void executePrimitive(
      INITIAL_STRUCTURE,
      INITIAL_PARAMETERS,
      INITIAL_CONSTRAINTS,
      'structural.dag',
      'spu.cpm_schedule',
      DEFAULT_CPM_CONFIG
    );

    fetch('/api/spu/passport')
      .then((r) => r.json())
      .then((data) => {
        if (!data.error) setPassport(data);
      })
      .catch(() => {});

    fetch('/api/spu/examples')
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data.examples)) setExamples(data.examples);
      })
      .catch(() => {});
  }, [executePrimitive]);

  const structuralModels = passport?.structural_models ?? [];
  const primitives = passport?.primitives ?? [];
  const domains = passport?.domains ?? [];

  const activePrimitive = useMemo(
    () => primitives.find((p) => p.primitive_id === primitiveId) ?? null,
    [primitives, primitiveId]
  );

  const activeModel = useMemo(
    () => structuralModels.find((m) => m.model_id === structuralModelId) ?? null,
    [structuralModels, structuralModelId]
  );

  const compatibilityHint = useMemo(() => {
    const reasons: string[] = [];
    if (
      activeModel &&
      !activeModel.supported_structure_types.includes(structure.structure_type)
    ) {
      reasons.push(
        `Model ${activeModel.model_id} does not support structure_type '${structure.structure_type}'.`
      );
    }
    if (
      activePrimitive &&
      !activePrimitive.supported_structure_types.includes(structure.structure_type)
    ) {
      reasons.push(
        `Primitive ${activePrimitive.primitive_id} expects: ${activePrimitive.supported_structure_types.join(', ')}.`
      );
    }
    if (activePrimitive && activeModel) {
      const missingCaps = activePrimitive.required_capabilities.filter(
        (c) => !activeModel.capabilities.includes(c)
      );
      if (missingCaps.length > 0) {
        reasons.push(
          `Model ${activeModel.model_id} lacks required capabilities: ${missingCaps.join(', ')}.`
        );
      }
    }
    return reasons;
  }, [activeModel, activePrimitive, structure.structure_type]);

  const selectedElement = useMemo(
    () => structure.elements.find((e) => e.id === selectedId) ?? null,
    [structure.elements, selectedId]
  );

  const selectedCpmSchedule = useMemo(() => {
    if (
      !selectedId ||
      executionResult?.spu.visualization_kind !== 'cpm_schedule' ||
      !Array.isArray(executionResult.report.payload?.activities)
    ) {
      return null;
    }
    const list = executionResult.report.payload.activities as ActivityScheduleRecord[];
    return list.find((a) => a.id === selectedId) ?? null;
  }, [selectedId, executionResult]);

  const handleLoadScenario = (scenario: SpuExampleScenario) => {
    setStructure(scenario.structure);
    setParameters(scenario.parameters);
    setConstraints(scenario.constraints);
    setStructuralModelId(scenario.structural_model_id);
    setPrimitiveId(scenario.primitive_id);
    setConfig(scenario.config);
    setSelectedId(null);
    void executePrimitive(
      scenario.structure,
      scenario.parameters,
      scenario.constraints,
      scenario.structural_model_id,
      scenario.primitive_id,
      scenario.config
    );
  };

  const handleSelectPrimitiveFromRegistry = (nextPrimitiveId: string) => {
    setPrimitiveId(nextPrimitiveId);
    const prim = primitives.find((p) => p.primitive_id === nextPrimitiveId);
    if (prim) {
      const matchingModel = structuralModels.find(
        (m) =>
          m.supported_structure_types.some((t) => prim.supported_structure_types.includes(t)) &&
          prim.required_capabilities.every((c) => m.capabilities.includes(c))
      );
      if (matchingModel) {
        setStructuralModelId(matchingModel.model_id);
      }
      if (nextPrimitiveId === 'spu.cpm_schedule' && Object.keys(config).length === 0) {
        setConfig(DEFAULT_CPM_CONFIG);
      }
    }
    setSection('workspace');
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-8 px-6 py-3.5">
          <button
            type="button"
            onClick={() => setSection('workspace')}
            className="text-lg font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0"
          >
            SPU Framework
          </button>

          <nav className="flex items-center gap-6 overflow-x-auto text-sm font-medium">
            {(
              [
                ['workspace', 'Workspace'],
                ['registry', 'Registry'],
                ['execution', 'Execution'],
                ['report', 'Report'],
                ['passport', 'Passport'],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setSection(key)}
                className={`border-b-2 py-1 transition-colors whitespace-nowrap shrink-0 ${
                  section === key
                    ? 'border-slate-900 text-slate-900'
                    : 'border-transparent text-slate-500 hover:text-slate-900'
                }`}
              >
                {label}
              </button>
            ))}
          </nav>

          <div className="flex items-center shrink-0">
            <button
              type="button"
              onClick={() =>
                executePrimitive(
                  structure,
                  parameters,
                  constraints,
                  structuralModelId,
                  primitiveId,
                  config
                )
              }
              disabled={executing}
              className="inline-flex items-center gap-2 rounded-md bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50 transition-colors whitespace-nowrap shrink-0"
            >
              <Play className="h-3.5 w-3.5" />
              {executing ? 'Executing…' : 'Execute Primitive'}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] px-6 py-6 space-y-6">
        <section className="flex flex-wrap items-center justify-between gap-4 border border-slate-200 bg-white rounded-lg px-5 py-3.5">
          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600">
            <span className="font-mono font-semibold text-slate-900">
              {structure.structure_id || 'Untitled'}
            </span>
            <span aria-hidden="true">·</span>
            <span className="font-mono">{structure.structure_type}</span>
            <span aria-hidden="true">·</span>
            <span className="tabular-nums">{structure.elements.length} elements</span>
            <span aria-hidden="true">·</span>
            <span className="tabular-nums">{structure.relationships.length} relationships</span>
            <span aria-hidden="true">·</span>
            <span className="font-mono text-slate-800">{primitiveId}</span>
            {activePrimitive && (
              <>
                <span aria-hidden="true">·</span>
                <span>Domain: {activePrimitive.domain_id}</span>
              </>
            )}
          </div>

          <div>
            {executionResult ? (
              <StatusReadout status={executionResult.report.status} />
            ) : (
              <span className="text-xs text-slate-400">Pending execution</span>
            )}
          </div>
        </section>

        {apiError && (
          <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{apiError}</span>
          </div>
        )}

        {section === 'workspace' && (
          <div className="space-y-4">
            <section className="border border-slate-200 bg-white rounded-lg p-4 space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
                <div className="md:col-span-4">
                  <label
                    htmlFor="spu-model-select"
                    className="block text-xs font-medium text-slate-600 mb-1"
                  >
                    Structural Model Adapter
                  </label>
                  <select
                    id="spu-model-select"
                    value={structuralModelId}
                    onChange={(e) => setStructuralModelId(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-sky-600 focus:outline-none"
                  >
                    {structuralModels.map((m) => (
                      <option key={m.model_id} value={m.model_id}>
                        {m.model_id} ({m.supported_structure_types.join(', ')})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="md:col-span-5">
                  <label
                    htmlFor="spu-primitive-select"
                    className="block text-xs font-medium text-slate-600 mb-1"
                  >
                    Computational Primitive (ACP Block)
                  </label>
                  <select
                    id="spu-primitive-select"
                    value={primitiveId}
                    onChange={(e) => {
                      const next = e.target.value;
                      setPrimitiveId(next);
                      if (next === 'spu.cpm_schedule' && Object.keys(config).length === 0) {
                        setConfig(DEFAULT_CPM_CONFIG);
                      }
                    }}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-sky-600 focus:outline-none"
                  >
                    {primitives.map((p) => (
                      <option key={p.primitive_id} value={p.primitive_id}>
                        {p.primitive_id} · domain: {p.domain_id} ({p.supported_structure_types.join(', ')})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="md:col-span-3 flex items-center justify-end gap-2">
                  <button
                    type="button"
                    onClick={validateTask}
                    disabled={validating}
                    className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 transition-colors whitespace-nowrap shrink-0"
                  >
                    <ShieldCheck className="h-3.5 w-3.5" />
                    {validating ? 'Validating…' : 'Validate Task'}
                  </button>
                </div>
              </div>

              {compatibilityHint.length > 0 && (
                <div className="rounded border border-amber-200 bg-amber-50/70 px-3.5 py-2 text-xs text-amber-800 space-y-0.5">
                  {compatibilityHint.map((msg, i) => (
                    <div key={i}>{msg}</div>
                  ))}
                </div>
              )}

              {validationResult && (
                <div
                  className={`rounded border px-3.5 py-2 text-xs flex items-start gap-2 ${
                    validationResult.valid
                      ? 'border-emerald-200 bg-emerald-50/60 text-emerald-800'
                      : 'border-red-200 bg-red-50/70 text-red-800'
                  }`}
                >
                  {validationResult.valid ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                  )}
                  <div className="space-y-1">
                    <div className="font-semibold">
                      {validationResult.valid
                        ? `Task structure and compatibility verified (${validationResult.structural_model_id} → ${validationResult.primitive_id})`
                        : `Task validation rejected (${validationResult.primitive_id})`}
                    </div>
                    {validationResult.diagnostics.map((d, i) => (
                      <div key={i} className="font-mono text-[11px]">
                        [{d.code}] {d.message}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {primitiveId === 'spu.cpm_schedule' && (
                <div className="flex flex-wrap items-center gap-4 border-t border-slate-100 pt-3 text-xs">
                  <span className="font-medium text-slate-600">CPM Primitive Config:</span>
                  <label className="inline-flex items-center gap-2 text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={config.allow_disconnected !== false}
                      onChange={(e) =>
                        setConfig({ ...config, allow_disconnected: e.target.checked })
                      }
                      className="rounded border-slate-300"
                    />
                    Allow disconnected components (DEGRADED)
                  </label>
                  <label className="inline-flex items-center gap-2 text-slate-700">
                    <span>Max critical paths:</span>
                    <input
                      type="number"
                      min={1}
                      max={256}
                      value={Number(config.max_critical_paths ?? 64)}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          max_critical_paths: Math.max(1, Number(e.target.value || 64)),
                        })
                      }
                      className="w-16 rounded border border-slate-300 px-2 py-1 font-mono text-xs tabular-nums"
                    />
                  </label>
                </div>
              )}
            </section>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              <div className="lg:col-span-6 space-y-4">
                <StructureEditor
                  structure={structure}
                  parameters={parameters}
                  constraints={constraints}
                  examples={examples}
                  selectedId={selectedId}
                  onChangeStructure={setStructure}
                  onChangeParameters={setParameters}
                  onChangeConstraints={setConstraints}
                  onSelectElement={setSelectedId}
                  onLoadScenario={handleLoadScenario}
                  onImportError={(msg) => setApiError(msg)}
                />
              </div>

              <div className="lg:col-span-6 space-y-4">
                <StructureGraph
                  structure={structure}
                  result={executionResult}
                  selectedId={selectedId}
                  onSelectElement={setSelectedId}
                  compact
                />

                {selectedElement && (
                  <div className="border border-slate-200 bg-white rounded-lg p-4 space-y-3">
                    <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                      <div className="text-xs font-semibold text-slate-900">
                        <span className="font-mono mr-2">{selectedElement.id}</span>
                        {selectedElement.label}
                      </div>
                      <span className="font-mono text-xs text-slate-500">
                        kind: {selectedElement.kind}
                      </span>
                    </div>

                    <div className="text-xs">
                      <div className="text-slate-500 mb-1">Element Attributes</div>
                      <div className="font-mono text-[11px] text-slate-800 bg-slate-50 border border-slate-200 rounded px-3 py-2">
                        {JSON.stringify(selectedElement.attributes)}
                      </div>
                    </div>

                    {selectedCpmSchedule && (
                      <div className="grid grid-cols-3 sm:grid-cols-6 gap-3 border-t border-slate-100 pt-3 text-xs tabular-nums">
                        <div>
                          <div className="text-slate-500">ES</div>
                          <div className="font-mono font-semibold">{selectedCpmSchedule.es}</div>
                        </div>
                        <div>
                          <div className="text-slate-500">EF</div>
                          <div className="font-mono font-semibold">{selectedCpmSchedule.ef}</div>
                        </div>
                        <div>
                          <div className="text-slate-500">LS</div>
                          <div className="font-mono font-semibold">{selectedCpmSchedule.ls}</div>
                        </div>
                        <div>
                          <div className="text-slate-500">LF</div>
                          <div className="font-mono font-semibold">{selectedCpmSchedule.lf}</div>
                        </div>
                        <div>
                          <div className="text-slate-500">TF</div>
                          <div className="font-mono font-semibold">{selectedCpmSchedule.tf}</div>
                        </div>
                        <div>
                          <div className="text-slate-500">FF</div>
                          <div className="font-mono font-semibold">{selectedCpmSchedule.ff}</div>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {executionResult && executionResult.report.diagnostics.length > 0 && (
                  <div className="border border-slate-200 bg-white rounded-lg p-4 space-y-2">
                    <div className="text-xs font-semibold text-slate-900">
                      Execution Diagnostics ({executionResult.report.diagnostics.length})
                    </div>
                    <div className="space-y-1.5">
                      {executionResult.report.diagnostics.map((d, i) => (
                        <div key={`${d.code}-${i}`} className="text-xs text-slate-700">
                          <span
                            className={`font-mono font-semibold mr-2 ${
                              d.level === 'ERROR'
                                ? 'text-red-700'
                                : d.level === 'WARNING'
                                ? 'text-amber-700'
                                : 'text-sky-700'
                            }`}
                          >
                            {d.code}
                          </span>
                          <span>{d.message}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {section === 'registry' && (
          <RegistryView
            domains={domains}
            structuralModels={structuralModels}
            primitives={primitives}
            selectedPrimitiveId={primitiveId}
            onSelectPrimitive={handleSelectPrimitiveFromRegistry}
          />
        )}

        {section === 'execution' && (
          <ExecutionView
            result={executionResult}
            selectedId={selectedId}
            onSelectElement={setSelectedId}
          />
        )}

        {section === 'report' && <EngineeringReportView result={executionResult} />}

        {section === 'passport' && <PassportView passport={passport} />}
      </main>
    </div>
  );
}
