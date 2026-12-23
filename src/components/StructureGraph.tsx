import { useMemo, useState } from 'react';
import { ZoomIn, ZoomOut, RotateCcw } from 'lucide-react';
import type {
  ActivityScheduleRecord,
  SpuExecutionResult,
  StructureModel,
} from '../types/spu';

interface StructureGraphProps {
  structure: StructureModel;
  result: SpuExecutionResult | null;
  selectedId: string | null;
  onSelectElement: (id: string | null) => void;
  compact?: boolean;
}

interface PositionedNode {
  id: string;
  kind: string;
  label: string;
  attributes: Record<string, unknown>;
  layer: number;
  row: number;
  x: number;
  y: number;
  cpm?: ActivityScheduleRecord;
}

const NODE_W = 196;
const NODE_H = 84;
const COL_GAP = 84;
const ROW_GAP = 32;
const PAD_X = 36;
const PAD_Y = 36;

export function StructureGraph({
  structure,
  result,
  selectedId,
  onSelectElement,
  compact = false,
}: StructureGraphProps) {
  const [zoom, setZoom] = useState<number>(1);

  const isCpmView = result?.spu.visualization_kind === 'cpm_schedule';
  const payload = result?.report.payload ?? null;

  const cpmScheduleMap = useMemo(() => {
    const map = new Map<string, ActivityScheduleRecord>();
    if (isCpmView && payload && Array.isArray(payload.activities)) {
      for (const act of payload.activities as ActivityScheduleRecord[]) {
        map.set(act.id, act);
      }
    }
    return map;
  }, [isCpmView, payload]);

  const criticalEdgeSet = useMemo(() => {
    const set = new Set<string>();
    if (isCpmView && payload && Array.isArray(payload.critical_paths)) {
      for (const path of payload.critical_paths as string[][]) {
        for (let i = 0; i < path.length - 1; i++) {
          set.add(`${path[i]}->${path[i + 1]}`);
        }
      }
    }
    return set;
  }, [isCpmView, payload]);

  const cycleEdgeSet = useMemo(() => {
    const set = new Set<string>();
    if (isCpmView && payload && Array.isArray(payload.cycle_path)) {
      const cycle = payload.cycle_path as string[];
      for (let i = 0; i < cycle.length - 1; i++) {
        set.add(`${cycle[i]}->${cycle[i + 1]}`);
      }
    }
    return set;
  }, [isCpmView, payload]);

  const layout = useMemo(() => {
    const elements = structure.elements;
    const known = new Set(elements.map((e) => e.id));
    const predsById = new Map<string, string[]>();
    for (const el of elements) predsById.set(el.id, []);
    for (const rel of structure.relationships) {
      if (known.has(rel.source_id) && known.has(rel.target_id)) {
        predsById.get(rel.target_id)?.push(rel.source_id);
      }
    }

    const layerMap = new Map<string, number>();
    const visiting = new Set<string>();
    const computeLayer = (id: string, depth: number): number => {
      if (layerMap.has(id)) return layerMap.get(id)!;
      if (visiting.has(id) || depth > elements.length + 1) return 0;
      visiting.add(id);
      let maxPred = -1;
      for (const p of predsById.get(id) ?? []) {
        if (p !== id) {
          maxPred = Math.max(maxPred, computeLayer(p, depth + 1));
        }
      }
      visiting.delete(id);
      const layer = maxPred + 1;
      layerMap.set(id, layer);
      return layer;
    };

    for (const el of elements) {
      if (el.id.trim()) computeLayer(el.id, 0);
    }

    const columns = new Map<number, typeof elements>();
    for (const el of elements) {
      const l = layerMap.get(el.id) ?? 0;
      if (!columns.has(l)) columns.set(l, []);
      columns.get(l)!.push(el);
    }

    const sortedLayers = Array.from(columns.keys()).sort((a, b) => a - b);
    let maxRows = 1;
    for (const l of sortedLayers) {
      const list = columns.get(l)!;
      list.sort((a, b) => a.id.localeCompare(b.id));
      maxRows = Math.max(maxRows, list.length);
    }

    const nodes: PositionedNode[] = [];
    const nodeById = new Map<string, PositionedNode>();
    const totalHeight = Math.max(1, maxRows) * (NODE_H + ROW_GAP) - ROW_GAP + PAD_Y * 2;

    for (const l of sortedLayers) {
      const list = columns.get(l)!;
      const colHeight = list.length * (NODE_H + ROW_GAP) - ROW_GAP;
      const startY = Math.max(PAD_Y, (totalHeight - colHeight) / 2);

      list.forEach((el, rowIdx) => {
        const node: PositionedNode = {
          id: el.id,
          kind: el.kind,
          label: el.label || el.id,
          attributes: el.attributes,
          layer: l,
          row: rowIdx,
          x: PAD_X + l * (NODE_W + COL_GAP),
          y: startY + rowIdx * (NODE_H + ROW_GAP),
          cpm: cpmScheduleMap.get(el.id),
        };
        nodes.push(node);
        nodeById.set(el.id, node);
      });
    }

    const edges: Array<{
      id: string;
      kind: string;
      from: PositionedNode;
      to: PositionedNode;
      isCritical: boolean;
      isCycle: boolean;
      isBackEdge: boolean;
    }> = [];

    for (const rel of structure.relationships) {
      const from = nodeById.get(rel.source_id);
      const to = nodeById.get(rel.target_id);
      if (!from || !to) continue;
      const edgeKey = `${rel.source_id}->${rel.target_id}`;
      edges.push({
        id: rel.id,
        kind: rel.kind,
        from,
        to,
        isCritical: criticalEdgeSet.has(edgeKey),
        isCycle: cycleEdgeSet.has(edgeKey),
        isBackEdge: from.layer >= to.layer,
      });
    }

    const width = Math.max(
      520,
      (sortedLayers.length > 0 ? sortedLayers[sortedLayers.length - 1] + 1 : 1) *
        (NODE_W + COL_GAP) -
        COL_GAP +
        PAD_X * 2
    );

    return {
      nodes,
      edges,
      width,
      height: Math.max(260, totalHeight),
    };
  }, [structure, cpmScheduleMap, criticalEdgeSet, cycleEdgeSet]);

  if (structure.elements.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-slate-300 bg-slate-50 text-sm text-slate-500">
        Add at least one structural element to visualize the model.
      </div>
    );
  }

  return (
    <div className="flex flex-col border border-slate-200 bg-white rounded-lg overflow-hidden">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5 bg-slate-50/70">
        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600">
          <span className="font-medium text-slate-900">
            Structure View ({structure.structure_type})
          </span>
          {isCpmView && (
            <>
              <span aria-hidden="true">·</span>
              <span className="inline-flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 rounded-xs bg-red-600" />
                Critical Path
              </span>
            </>
          )}
          {cycleEdgeSet.size > 0 && (
            <>
              <span aria-hidden="true">·</span>
              <span className="inline-flex items-center gap-1.5 text-amber-700 font-medium">
                <span className="inline-block h-2.5 w-2.5 rounded-xs bg-amber-600" />
                Detected Cycle
              </span>
            </>
          )}
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.6, Number((z - 0.15).toFixed(2))))}
            className="inline-flex items-center justify-center rounded p-1.5 text-slate-600 hover:bg-slate-200/70 hover:text-slate-900 transition-colors"
            title="Zoom out"
            aria-label="Zoom out"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <span className="w-12 text-center font-mono text-xs text-slate-600 tabular-nums">
            {Math.round(zoom * 100)}%
          </span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(1.6, Number((z + 0.15).toFixed(2))))}
            className="inline-flex items-center justify-center rounded p-1.5 text-slate-600 hover:bg-slate-200/70 hover:text-slate-900 transition-colors"
            title="Zoom in"
            aria-label="Zoom in"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setZoom(1)}
            className="inline-flex items-center justify-center rounded p-1.5 text-slate-600 hover:bg-slate-200/70 hover:text-slate-900 transition-colors"
            title="Reset zoom"
            aria-label="Reset zoom"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div
        className={`overflow-auto bg-slate-50/40 ${compact ? 'h-[360px]' : 'h-[480px]'}`}
        style={{
          backgroundImage: 'radial-gradient(#cbd5e1 1px, transparent 1px)',
          backgroundSize: '20px 20px',
        }}
      >
        <svg
          width={layout.width * zoom}
          height={layout.height * zoom}
          viewBox={`0 0 ${layout.width} ${layout.height}`}
          className="block select-none"
        >
          <defs>
            <marker id="spu-arrow-default" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#94a3b8" />
            </marker>
            <marker id="spu-arrow-critical" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#dc2626" />
            </marker>
            <marker id="spu-arrow-cycle" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#d97706" />
            </marker>
          </defs>

          {layout.edges.map((edge, idx) => {
            if (edge.from.id === edge.to.id) {
              const cx = edge.from.x + NODE_W / 2;
              const cy = edge.from.y;
              return (
                <path
                  key={`${edge.id}-${idx}`}
                  d={`M ${cx - 24} ${cy} C ${cx - 24} ${cy - 36}, ${cx + 24} ${cy - 36}, ${cx + 24} ${cy}`}
                  fill="none"
                  stroke="#d97706"
                  strokeWidth={2}
                  strokeDasharray="4 3"
                  markerEnd="url(#spu-arrow-cycle)"
                />
              );
            }

            const x1 = edge.from.x + NODE_W;
            const y1 = edge.from.y + NODE_H / 2;
            const x2 = edge.to.x;
            const y2 = edge.to.y + NODE_H / 2;

            const d = edge.isBackEdge
              ? `M ${edge.from.x + NODE_W / 2} ${edge.from.y} C ${edge.from.x + NODE_W / 2} ${Math.min(edge.from.y, edge.to.y) - 34}, ${edge.to.x + NODE_W / 2} ${Math.min(edge.from.y, edge.to.y) - 34}, ${edge.to.x + NODE_W / 2} ${edge.to.y}`
              : `M ${x1} ${y1} C ${x1 + Math.max(32, (x2 - x1) * 0.5)} ${y1}, ${x2 - Math.max(32, (x2 - x1) * 0.5)} ${y2}, ${x2} ${y2}`;

            const stroke = edge.isCycle ? '#d97706' : edge.isCritical ? '#dc2626' : '#94a3b8';
            const marker = edge.isCycle
              ? 'url(#spu-arrow-cycle)'
              : edge.isCritical
              ? 'url(#spu-arrow-critical)'
              : 'url(#spu-arrow-default)';

            return (
              <path
                key={`${edge.id}-${idx}`}
                d={d}
                fill="none"
                stroke={stroke}
                strokeWidth={edge.isCritical || edge.isCycle ? 2.25 : 1.5}
                strokeDasharray={edge.isCycle ? '5 3' : undefined}
                markerEnd={marker}
              />
            );
          })}

          {layout.nodes.map((node) => {
            const isCritical = Boolean(node.cpm?.critical);
            const isSelected = selectedId === node.id;
            const isCycleNode =
              isCpmView &&
              Array.isArray(payload?.cycle_path) &&
              (payload.cycle_path as string[]).includes(node.id);

            const borderColor = isSelected
              ? '#0284c7'
              : isCycleNode
              ? '#d97706'
              : isCritical
              ? '#dc2626'
              : '#cbd5e1';

            const headerFill = isCycleNode
              ? '#fef3c7'
              : isCritical
              ? '#fef2f2'
              : '#f8fafc';

            const attrKeys = Object.keys(node.attributes);
            const footerText = node.cpm
              ? `ES ${node.cpm.es} · EF ${node.cpm.ef} · TF ${node.cpm.tf}`
              : attrKeys.length > 0
              ? attrKeys
                  .slice(0, 2)
                  .map((k) => `${k}: ${String(node.attributes[k])}`)
                  .join(' · ')
              : `kind: ${node.kind}`;

            return (
              <g
                key={`${node.id}-${node.layer}-${node.row}`}
                transform={`translate(${node.x}, ${node.y})`}
                onClick={() => onSelectElement(isSelected ? null : node.id)}
                className="cursor-pointer"
              >
                <rect
                  width={NODE_W}
                  height={NODE_H}
                  rx={6}
                  fill="#ffffff"
                  stroke={borderColor}
                  strokeWidth={isSelected || isCritical || isCycleNode ? 2 : 1.25}
                />
                <path
                  d={`M 0 6 A 6 6 0 0 1 6 0 L ${NODE_W - 6} 0 A 6 6 0 0 1 ${NODE_W} 6 L ${NODE_W} 26 L 0 26 Z`}
                  fill={headerFill}
                />
                <line x1={0} y1={26} x2={NODE_W} y2={26} stroke="#e2e8f0" strokeWidth={1} />

                <text
                  x={10}
                  y={17}
                  fontSize={12}
                  fontWeight={700}
                  fontFamily="JetBrains Mono, monospace"
                  fill={isCritical ? '#b91c1c' : '#0f172a'}
                >
                  {node.id}
                </text>

                <text
                  x={NODE_W - 10}
                  y={17}
                  textAnchor="end"
                  fontSize={10.5}
                  fontFamily="JetBrains Mono, monospace"
                  fill="#64748b"
                >
                  {node.kind}
                </text>

                <text
                  x={10}
                  y={45}
                  fontSize={12}
                  fontWeight={500}
                  fontFamily="DM Sans, sans-serif"
                  fill="#0f172a"
                >
                  {node.label.length > 23 ? `${node.label.slice(0, 22)}…` : node.label}
                </text>

                <line x1={0} y1={56} x2={NODE_W} y2={56} stroke="#f1f5f9" strokeWidth={1} />

                <text
                  x={10}
                  y={72}
                  fontSize={10.5}
                  fontFamily="JetBrains Mono, monospace"
                  fill="#475569"
                >
                  {footerText.length > 28 ? `${footerText.slice(0, 27)}…` : footerText}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
