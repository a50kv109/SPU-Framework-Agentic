import type { ActivityScheduleRecord, SpuExecutionResult } from '../types/spu';
import { CpmTimelineChart } from './CpmTimelineChart';

interface ExecutionViewProps {
  result: SpuExecutionResult | null;
  selectedId: string | null;
  onSelectElement: (id: string) => void;
}

export function ExecutionView({
  result,
  selectedId,
  onSelectElement,
}: ExecutionViewProps) {
  if (!result) {
    return (
      <div className="border border-slate-200 bg-white rounded-lg p-8 text-center text-sm text-slate-500">
        Execute a primitive from Workspace to inspect domain computation results.
      </div>
    );
  }

  const { spu, report } = result;
  const payload = report.payload;

  if (!payload) {
    return (
      <div className="border border-slate-200 bg-white rounded-lg p-8 text-center space-y-2">
        <div className="text-sm font-semibold text-slate-900">
          No Payload Returned ({report.status})
        </div>
        <p className="text-xs text-slate-500">
          Execution stopped before domain computation due to input validation or structural compatibility failure. Check Diagnostics in Report.
        </p>
      </div>
    );
  }

  // Pluggable Domain Visualization 1: CPM Scheduling (Industrial SPU)
  if (spu.visualization_kind === 'cpm_schedule') {
    if (!payload.cpm_executed) {
      return (
        <div className="border border-slate-200 bg-white rounded-lg p-8 text-center space-y-2">
          <div className="text-sm font-semibold text-slate-900">
            CPM Calculation Blocked by Network Validation ({report.status})
          </div>
          <p className="text-xs text-slate-500">
            Invalid or cyclic DAG structures cannot enter CPM forward/backward passes.
          </p>
        </div>
      );
    }

    const activities = (payload.activities ?? []) as ActivityScheduleRecord[];
    const criticalActivities = (payload.critical_activities ?? []) as string[];
    const criticalPaths = (payload.critical_paths ?? []) as string[][];
    const unit = String(payload.unit ?? 'day');
    const duration = Number(payload.project_duration ?? 0);

    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 md:grid-cols-4 border border-slate-200 bg-white rounded-lg divide-y md:divide-y-0 md:divide-x divide-slate-200">
          <div className="p-4">
            <div className="text-xs text-slate-500">Total Project Duration</div>
            <div className="mt-1 font-mono text-xl font-bold text-slate-900 tabular-nums">
              {duration} {unit}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">Critical Activities</div>
            <div className="mt-1 font-mono text-xl font-bold text-red-700 tabular-nums">
              {criticalActivities.length} / {activities.length}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">Critical Path Count</div>
            <div className="mt-1 font-mono text-xl font-bold text-slate-900 tabular-nums">
              {criticalPaths.length}
            </div>
          </div>
          <div className="p-4">
            <div className="text-xs text-slate-500">Primary Critical Path</div>
            <div className="mt-1 font-mono text-sm font-semibold text-red-700">
              {criticalPaths[0]?.join(' → ') ?? '—'}
            </div>
          </div>
        </div>

        <CpmTimelineChart
          activities={activities}
          projectDuration={duration}
          unit={unit}
          selectedId={selectedId}
          onSelectActivity={onSelectElement}
        />

        <div className="border border-slate-200 bg-white rounded-lg overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3 bg-slate-50/70">
            <h3 className="text-sm font-semibold text-slate-900">
              Industrial SPU · CPM Schedule Matrix
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/50 text-slate-600 font-medium">
                  <th className="px-4 py-2.5">ID</th>
                  <th className="px-4 py-2.5">Name</th>
                  <th className="px-4 py-2.5 text-right">Duration</th>
                  <th className="px-4 py-2.5 text-right">ES</th>
                  <th className="px-4 py-2.5 text-right">EF</th>
                  <th className="px-4 py-2.5 text-right">LS</th>
                  <th className="px-4 py-2.5 text-right">LF</th>
                  <th className="px-4 py-2.5 text-right">TF</th>
                  <th className="px-4 py-2.5 text-right">FF</th>
                  <th className="px-4 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {activities.map((act) => (
                  <tr
                    key={act.id}
                    onClick={() => onSelectElement(act.id)}
                    className={`cursor-pointer transition-colors ${
                      selectedId === act.id ? 'bg-sky-50/80' : 'hover:bg-slate-50/70'
                    }`}
                  >
                    <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">{act.id}</td>
                    <td className="px-4 py-2.5 text-slate-800">{act.name}</td>
                    <td className="px-4 py-2.5 text-right font-mono">{act.duration}</td>
                    <td className="px-4 py-2.5 text-right font-mono">{act.es}</td>
                    <td className="px-4 py-2.5 text-right font-mono">{act.ef}</td>
                    <td className="px-4 py-2.5 text-right font-mono">{act.ls}</td>
                    <td className="px-4 py-2.5 text-right font-mono">{act.lf}</td>
                    <td className="px-4 py-2.5 text-right font-mono font-semibold">{act.tf}</td>
                    <td className="px-4 py-2.5 text-right font-mono">{act.ff}</td>
                    <td className="px-4 py-2.5 font-mono font-semibold">
                      <span className={act.critical ? 'text-red-700' : 'text-slate-500'}>
                        {act.critical ? 'CRITICAL' : 'FLOAT'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  // Pluggable Domain Visualization 2: Digital Workflow / Generic Summary / Custom Audit
  return (
    <div className="space-y-6">
      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">
            Domain Result Inspector · {spu.primitive_id}
          </h3>
          <p className="text-xs text-slate-500">
            Domain {spu.domain_id} · Structural Model {spu.structural_model_id} · Non-CPM structured output
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-slate-200">
          {Object.entries(payload)
            .filter(([, val]) => typeof val !== 'object' || val === null || Array.isArray(val))
            .slice(0, 6)
            .map(([k, val]) => (
              <div key={k} className="p-4">
                <div className="text-xs text-slate-500 font-mono">{k}</div>
                <div className="mt-1 font-mono text-base font-semibold text-slate-900 tabular-nums break-words">
                  {Array.isArray(val) ? (val.length > 0 ? val.join(', ') : '—') : String(val)}
                </div>
              </div>
            ))}
        </div>
      </section>

      <section className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 bg-slate-50/70">
          <h3 className="text-sm font-semibold text-slate-900">Structured Output Payload</h3>
        </div>
        <pre className="max-h-96 overflow-auto bg-slate-950 p-4 font-mono text-xs text-slate-100 leading-relaxed">
          {JSON.stringify(payload, null, 2)}
        </pre>
      </section>
    </div>
  );
}
