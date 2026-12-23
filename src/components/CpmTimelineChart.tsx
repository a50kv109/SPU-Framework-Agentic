import type { ActivityScheduleRecord } from '../types/spu';

interface CpmTimelineChartProps {
  activities: ActivityScheduleRecord[];
  projectDuration: number;
  unit: string;
  selectedId: string | null;
  onSelectActivity: (id: string) => void;
}

export function CpmTimelineChart({
  activities,
  projectDuration,
  unit,
  selectedId,
  onSelectActivity,
}: CpmTimelineChartProps) {
  if (activities.length === 0) {
    return null;
  }

  const horizon = Math.max(projectDuration, 1);
  const tickCount = 6;
  const ticks = Array.from({ length: tickCount + 1 }, (_, i) =>
    Number(((horizon * i) / tickCount).toFixed(2))
  );

  return (
    <div className="border border-slate-200 bg-white rounded-lg overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-4 py-3 bg-slate-50/70">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Schedule Horizon & Float Waterfall
          </h3>
          <p className="text-xs text-slate-500">
            Early window [ES, EF] with Total Float slack extension to LF ({projectDuration} {unit} total)
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs text-slate-600">
          <span className="inline-flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-3.5 rounded-xs bg-red-600" />
            Critical (TF = 0)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-3.5 rounded-xs bg-sky-600" />
            Execution Window
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-3.5 rounded-xs border border-amber-400 bg-amber-100" />
            Total Float
          </span>
        </div>
      </div>

      <div className="p-4 space-y-2.5">
        <div className="grid grid-cols-[180px_1fr] items-center gap-4 pb-1 border-b border-slate-100 text-[11px] font-mono text-slate-500 tabular-nums">
          <span>Activity</span>
          <div className="relative h-4">
            {ticks.map((t, idx) => (
              <span
                key={idx}
                className="absolute -translate-x-1/2"
                style={{ left: `${(t / horizon) * 100}%` }}
              >
                {t}
              </span>
            ))}
          </div>
        </div>

        {activities.map((act) => {
          const leftPct = (act.es / horizon) * 100;
          const widthPct = Math.max(
            act.duration === 0 ? 1.2 : 0.8,
            (act.duration / horizon) * 100
          );
          const floatPct = (act.tf / horizon) * 100;
          const isSelected = selectedId === act.id;

          return (
            <button
              key={act.id}
              type="button"
              onClick={() => onSelectActivity(act.id)}
              className={`w-full grid grid-cols-[180px_1fr] items-center gap-4 rounded px-2 py-1.5 text-left transition-colors ${
                isSelected ? 'bg-sky-50/80' : 'hover:bg-slate-50'
              }`}
            >
              <div className="min-w-0 truncate">
                <span className="font-mono text-xs font-semibold text-slate-900 mr-2">
                  {act.id}
                </span>
                <span className="text-xs text-slate-600 truncate">{act.name}</span>
              </div>

              <div className="relative h-6 rounded bg-slate-100/80 overflow-hidden">
                {ticks.slice(1, -1).map((t, idx) => (
                  <div
                    key={idx}
                    className="absolute top-0 bottom-0 border-l border-slate-200/70"
                    style={{ left: `${(t / horizon) * 100}%` }}
                  />
                ))}

                {act.tf > 0 && (
                  <div
                    className="absolute top-1.5 bottom-1.5 rounded-r border border-amber-300 bg-amber-100/90"
                    style={{
                      left: `${leftPct + widthPct}%`,
                      width: `${Math.min(100 - (leftPct + widthPct), floatPct)}%`,
                    }}
                    title={`Total Float: ${act.tf} ${unit}`}
                  />
                )}

                <div
                  className={`absolute top-1 bottom-1 rounded-xs transition-all ${
                    act.critical ? 'bg-red-600' : 'bg-sky-600'
                  }`}
                  style={{
                    left: `${leftPct}%`,
                    width: `${Math.min(100 - leftPct, widthPct)}%`,
                  }}
                  title={`${act.id}: ES ${act.es}, EF ${act.ef}, Duration ${act.duration}`}
                />
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
