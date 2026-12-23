import type { AcpStatus } from '../types/spu';

interface StatusReadoutProps {
  status: AcpStatus;
}

const STATUS_STYLES: Record<AcpStatus, { text: string; label: string }> = {
  VALID: { text: 'text-emerald-700', label: 'VALID — Structure & Primitive Verified' },
  DEGRADED: { text: 'text-amber-700', label: 'DEGRADED — Verified with Advisories' },
  VIOLATION: { text: 'text-red-700', label: 'VIOLATION — Domain Constraint Failed' },
  INVALID_INPUT: { text: 'text-red-700', label: 'INVALID_INPUT — Contract Input Rejected' },
  ERROR: { text: 'text-red-800', label: 'ERROR — Execution Fault' },
};

export function StatusReadout({ status }: StatusReadoutProps) {
  const cfg = STATUS_STYLES[status];
  return <span className={`font-mono text-xs font-semibold ${cfg.text}`}>{cfg.label}</span>;
}
