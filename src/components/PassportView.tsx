import { useState } from 'react';
import { Play, CheckCircle2, XCircle } from 'lucide-react';
import type { SpuPassportResponse, TestSuiteResponse } from '../types/spu';

interface PassportViewProps {
  passport: SpuPassportResponse | null;
}

export function PassportView({ passport }: PassportViewProps) {
  const [testResult, setTestResult] = useState<TestSuiteResponse | null>(null);
  const [runningTests, setRunningTests] = useState(false);
  const [testError, setTestError] = useState<string | null>(null);
  const [selectedPrimitiveId, setSelectedPrimitiveId] = useState<string>('');

  const handleRunTests = async () => {
    setRunningTests(true);
    setTestError(null);
    try {
      const res = await fetch('/api/spu/run-tests', { method: 'POST' });
      const data = await res.json();
      if (!res.ok) {
        setTestError(data.error ?? 'Failed to run verification tests');
      } else {
        setTestResult(data);
      }
    } catch (err) {
      setTestError(err instanceof Error ? err.message : 'Network error running tests');
    } finally {
      setRunningTests(false);
    }
  };

  if (!passport) {
    return (
      <div className="border border-slate-200 bg-white rounded-lg p-8 text-center text-sm text-slate-500">
        Loading SPU Framework 0.2.0 passport from Python composition root…
      </div>
    );
  }

  const activePrimitive =
    passport.primitives.find((p) => p.primitive_id === selectedPrimitiveId) ??
    passport.primitives[0] ??
    null;

  return (
    <div className="space-y-6">
      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              SPU Framework Architecture Passport
            </h2>
            <p className="text-xs text-slate-500">
              Three-layer separation: Unmodified ACP Core {passport.acp_core_version} · Domain-Neutral SPU Core {passport.spu_core_version} · Pluggable Domain Primitives
            </p>
          </div>
          <span className="font-mono text-xs font-semibold text-slate-700">
            SPU {passport.spu_core_version} · ACP {passport.acp_core_version}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-slate-200">
          <div className="p-4 space-y-2 text-xs">
            <div className="font-semibold text-slate-900">Level 1 · ACP Core</div>
            <div className="flex justify-between">
              <span className="text-slate-500">Core Version</span>
              <span className="font-mono text-slate-900">{passport.acp_core_version}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Contract Version</span>
              <span className="font-mono text-slate-900">{passport.acp_contract_version}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Invocation Mode</span>
              <span className="font-mono text-emerald-700">safe_invoke()</span>
            </div>
          </div>

          <div className="p-4 space-y-2 text-xs">
            <div className="font-semibold text-slate-900">Level 2 · SPU Core</div>
            <div className="flex justify-between">
              <span className="text-slate-500">SPU Core Version</span>
              <span className="font-mono text-slate-900">{passport.spu_core_version}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Structural Models</span>
              <span className="font-mono tabular-nums text-slate-900">
                {passport.structural_models.length}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Domain Coupling</span>
              <span className="font-mono text-emerald-700">Zero CPM / Domain Imports</span>
            </div>
          </div>

          <div className="p-4 space-y-2 text-xs">
            <div className="font-semibold text-slate-900">Level 3 · Registered Extensions</div>
            <div className="flex justify-between">
              <span className="text-slate-500">Domain Frameworks</span>
              <span className="font-mono tabular-nums text-slate-900">
                {passport.domains.length}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Registered Primitives</span>
              <span className="font-mono tabular-nums text-slate-900">
                {passport.primitives.length}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Framework Name</span>
              <span className="font-mono text-slate-900">{passport.framework}</span>
            </div>
          </div>
        </div>
      </section>

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Automated Verification Suite
            </h3>
            <p className="text-xs text-slate-500">
              Runs Python unittest suites for SPU Core 0.2.0 + examples + CPM migration, unmodified ACP Core 2.0.0, and legacy acp-spu 0.1.0
            </p>
          </div>
          <button
            type="button"
            onClick={handleRunTests}
            disabled={runningTests}
            className="inline-flex items-center gap-1.5 rounded bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50 transition-colors whitespace-nowrap shrink-0"
          >
            <Play className="h-3.5 w-3.5" />
            {runningTests ? 'Running Python Tests…' : 'Run Verification Suite'}
          </button>
        </div>

        <div className="p-5">
          {testError && (
            <div className="rounded border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">
              {testError}
            </div>
          )}

          {!testResult && !testError && (
            <p className="text-xs text-slate-500">
              Click Run Verification Suite to invoke Python unittest across all three verification layers.
            </p>
          )}

          {testResult && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              <div className="rounded border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-900">
                    SPU Framework 0.2.0
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 font-mono text-xs font-semibold ${
                      testResult.spu_framework.passed ? 'text-emerald-700' : 'text-red-700'
                    }`}
                  >
                    {testResult.spu_framework.passed ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <XCircle className="h-3.5 w-3.5" />
                    )}
                    {testResult.spu_framework.passed ? 'PASSED' : 'FAILED'} · {testResult.spu_framework.tests_run}
                  </span>
                </div>
                <pre className="mt-3 max-h-56 overflow-auto rounded bg-slate-950 p-3 font-mono text-[11px] text-slate-200">
                  {testResult.spu_framework.output}
                </pre>
              </div>

              <div className="rounded border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-900">
                    ACP Core 2.0.0 Baseline
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 font-mono text-xs font-semibold ${
                      testResult.core.passed ? 'text-emerald-700' : 'text-red-700'
                    }`}
                  >
                    {testResult.core.passed ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <XCircle className="h-3.5 w-3.5" />
                    )}
                    {testResult.core.passed ? 'PASSED' : 'FAILED'}
                  </span>
                </div>
                <pre className="mt-3 max-h-56 overflow-auto rounded bg-slate-950 p-3 font-mono text-[11px] text-slate-200">
                  {testResult.core.output}
                </pre>
              </div>

              {testResult.legacy_cpm && (
                <div className="rounded border border-slate-200 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-900">
                      Legacy ACP-SPU 0.1.0
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 font-mono text-xs font-semibold ${
                        testResult.legacy_cpm.passed ? 'text-emerald-700' : 'text-red-700'
                      }`}
                    >
                      {testResult.legacy_cpm.passed ? (
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      ) : (
                        <XCircle className="h-3.5 w-3.5" />
                      )}
                      {testResult.legacy_cpm.passed ? 'PASSED' : 'FAILED'} · {testResult.legacy_cpm.tests_run}
                    </span>
                  </div>
                  <pre className="mt-3 max-h-56 overflow-auto rounded bg-slate-950 p-3 font-mono text-[11px] text-slate-200">
                    {testResult.legacy_cpm.output}
                  </pre>
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {activePrimitive && (
        <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-5 py-3 bg-slate-50/70">
            <h3 className="text-sm font-semibold text-slate-900">
              ACP BlockSpec Contract Inspector
            </h3>
            <select
              value={activePrimitive.primitive_id}
              onChange={(e) => setSelectedPrimitiveId(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 font-mono text-xs text-slate-900 focus:border-sky-600 focus:outline-none"
            >
              {passport.primitives.map((p) => (
                <option key={p.primitive_id} value={p.primitive_id}>
                  {p.primitive_id} ({p.domain_id})
                </option>
              ))}
            </select>
          </div>
          <pre className="max-h-80 overflow-auto bg-slate-950 p-4 font-mono text-xs text-slate-100 leading-relaxed">
            {JSON.stringify(activePrimitive.block_spec, null, 2)}
          </pre>
        </section>
      )}
    </div>
  );
}
