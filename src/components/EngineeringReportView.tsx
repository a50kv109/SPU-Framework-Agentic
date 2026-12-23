import { useState } from 'react';
import { Copy, Check, Download } from 'lucide-react';
import type { SpuExecutionResult } from '../types/spu';
import { StatusReadout } from './StatusReadout';

interface EngineeringReportViewProps {
  result: SpuExecutionResult | null;
}

export function EngineeringReportView({ result }: EngineeringReportViewProps) {
  const [copied, setCopied] = useState(false);

  if (!result) {
    return (
      <div className="border border-slate-200 bg-white rounded-lg p-8 text-center text-sm text-slate-500">
        Execute a primitive to inspect the SPU wrapper metadata and ACP Core 2.0 ComputationReport.
      </div>
    );
  }

  const { spu, report } = result;
  const canonicalJson = JSON.stringify(result, null, 2);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(canonicalJson);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API unavailable in restricted frames
    }
  };

  const handleDownloadReport = () => {
    const blob = new Blob([canonicalJson], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${(spu.structure_id || 'spu').toLowerCase()}-${spu.primitive_id}-report.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              SPU Execution Context & ACP ComputationReport
            </h2>
            <p className="text-xs text-slate-500">
              Structure {spu.structure_id} ({spu.structure_type}) · Model {spu.structural_model_id} · Primitive {spu.primitive_id} v{spu.primitive_version}
            </p>
          </div>
          <StatusReadout status={report.status} />
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-slate-200 border-b border-slate-200">
          <div className="p-4">
            <div className="text-xs text-slate-500">Domain Framework</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
              {spu.domain_id}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">Structural Model</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
              {spu.structural_model_id}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">SPU Pre-Validation</div>
            <div
              className={`mt-1 font-mono text-sm font-semibold ${
                spu.spu_validation_passed ? 'text-emerald-700' : 'text-red-700'
              }`}
            >
              {spu.spu_validation_passed ? 'PASSED' : 'BLOCKED'}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">Visualization Kind</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
              {spu.visualization_kind}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-slate-200">
          <div className="p-4">
            <div className="text-xs text-slate-500">ACP Execution Outcome</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
              {report.execution_outcome}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">ACP Input Validity</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
              {report.input_validity}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">ACP Domain Evaluation</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900">
              {report.domain_evaluation}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">Config Fingerprint (SHA-256)</div>
            <div
              className="mt-1 font-mono text-xs text-slate-700 truncate"
              title={report.config_fingerprint ?? 'None'}
            >
              {report.config_fingerprint ? `${report.config_fingerprint.slice(0, 16)}…` : 'None'}
            </div>
          </div>
        </div>
      </section>

      {spu.spu_diagnostics.length > 0 && (
        <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3 bg-slate-50/70">
            <h3 className="text-sm font-semibold text-slate-900">
              SPU Core Structural & Compatibility Diagnostics ({spu.spu_diagnostics.length})
            </h3>
          </div>
          <div className="divide-y divide-slate-100">
            {spu.spu_diagnostics.map((diag, idx) => (
              <div key={`${diag.code}-${idx}`} className="px-5 py-3 flex flex-col gap-1">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span
                    className={`font-mono font-semibold ${
                      diag.level === 'ERROR'
                        ? 'text-red-700'
                        : diag.level === 'WARNING'
                        ? 'text-amber-700'
                        : 'text-sky-700'
                    }`}
                  >
                    {diag.level}
                  </span>
                  <span aria-hidden="true" className="text-slate-300">·</span>
                  <span className="font-mono font-medium text-slate-900">{diag.code}</span>
                  <span aria-hidden="true" className="text-slate-300">·</span>
                  <span className="text-slate-500">{diag.category}</span>
                  {diag.field && (
                    <>
                      <span aria-hidden="true" className="text-slate-300">·</span>
                      <span className="font-mono text-slate-600">{diag.field}</span>
                    </>
                  )}
                </div>
                <p className="text-xs text-slate-700">{diag.message}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">
            ACP Verification Checks ({report.checks.length})
          </h3>
        </div>
        {report.checks.length === 0 ? (
          <div className="px-5 py-6 text-xs text-slate-500">
            No domain checks were executed because validation rejected the input or compatibility failed.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/50 text-slate-600 font-medium">
                  <th className="px-4 py-2.5">Check ID</th>
                  <th className="px-4 py-2.5">Outcome</th>
                  <th className="px-4 py-2.5">Severity</th>
                  <th className="px-4 py-2.5 text-right">Observed</th>
                  <th className="px-4 py-2.5 text-right">Limit</th>
                  <th className="px-4 py-2.5 text-right">Margin</th>
                  <th className="px-4 py-2.5">Unit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {report.checks.map((chk) => (
                  <tr key={chk.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-2.5 font-mono text-slate-900">{chk.id}</td>
                    <td className="px-4 py-2.5 font-mono font-semibold">
                      <span className={chk.passed ? 'text-emerald-700' : 'text-red-700'}>
                        {chk.passed ? 'PASS' : 'FAIL'}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-600">{chk.severity}</td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums text-slate-900">
                      {String(chk.observed ?? '—')}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums text-slate-700">
                      {String(chk.limit ?? '—')}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums text-slate-700">
                      {chk.margin !== null ? chk.margin : '—'}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">{chk.unit ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">
            ACP Diagnostic Log ({report.diagnostics.length})
          </h3>
        </div>
        {report.diagnostics.length === 0 ? (
          <div className="px-5 py-6 text-xs text-slate-500">
            No ACP diagnostics emitted.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {report.diagnostics.map((diag, idx) => {
              const levelColor =
                diag.level === 'ERROR'
                  ? 'text-red-700'
                  : diag.level === 'WARNING'
                  ? 'text-amber-700'
                  : 'text-sky-700';
              return (
                <div key={`${diag.code}-${idx}`} className="px-5 py-3 flex flex-col gap-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className={`font-mono font-semibold ${levelColor}`}>
                      {diag.level}
                    </span>
                    <span aria-hidden="true" className="text-slate-300">·</span>
                    <span className="font-mono font-medium text-slate-900">{diag.code}</span>
                    <span aria-hidden="true" className="text-slate-300">·</span>
                    <span className="text-slate-500">{diag.category}</span>
                    {diag.field && (
                      <>
                        <span aria-hidden="true" className="text-slate-300">·</span>
                        <span className="font-mono text-slate-600">{diag.field}</span>
                      </>
                    )}
                  </div>
                  <p className="text-xs text-slate-700">{diag.message}</p>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">
            Canonical SPU + ACP Execution Result JSON
          </h3>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition-colors"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? 'Copied' : 'Copy JSON'}
            </button>
            <button
              type="button"
              onClick={handleDownloadReport}
              className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition-colors"
            >
              <Download className="h-3.5 w-3.5" />
              Download JSON
            </button>
          </div>
        </div>
        <pre className="max-h-96 overflow-auto bg-slate-950 p-4 font-mono text-xs text-slate-100 leading-relaxed">
          {canonicalJson}
        </pre>
      </section>
    </div>
  );
}
