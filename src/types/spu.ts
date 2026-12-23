export type StructureType =
  | 'directed_graph'
  | 'dag'
  | 'entity_relation'
  | 'generic_structure'
  | 'workflow_graph';

export interface StructureElement {
  id: string;
  kind: string;
  label: string;
  attributes: Record<string, unknown>;
}

export interface StructureRelationship {
  id: string;
  kind: string;
  source_id: string;
  target_id: string;
  attributes: Record<string, unknown>;
}

export interface StructureModel {
  structure_id: string;
  structure_type: StructureType;
  schema_version: string;
  elements: StructureElement[];
  relationships: StructureRelationship[];
  metadata: Record<string, unknown>;
}

export interface ParameterSpec {
  name: string;
  value: unknown;
  data_type: 'string' | 'number' | 'integer' | 'boolean' | 'object' | 'array';
  unit: string | null;
  metadata?: Record<string, unknown>;
}

export interface ConstraintSpec {
  constraint_id: string;
  kind: string;
  target_ids: string[];
  expression: Record<string, unknown>;
  severity: 'INFO' | 'WARNING' | 'ERROR';
}

export type AcpStatus = 'VALID' | 'DEGRADED' | 'VIOLATION' | 'INVALID_INPUT' | 'ERROR';
export type ExecutionOutcome = 'COMPLETED' | 'FAILED';
export type InputValidity = 'VALID' | 'INVALID' | 'NOT_CHECKED';
export type DomainEvaluation = 'VALID' | 'DEGRADED' | 'VIOLATION' | 'NOT_EVALUATED';

export interface CheckOutcome {
  id: string;
  passed: boolean;
  severity: 'INFO' | 'WARNING' | 'VIOLATION';
  observed: number | string | boolean | null;
  limit: number | string | boolean | null;
  margin: number | null;
  unit: string | null;
}

export interface DiagnosticItem {
  code: string;
  category: 'INPUT' | 'DOMAIN' | 'EXECUTION' | 'COMPATIBILITY';
  level: 'INFO' | 'WARNING' | 'ERROR';
  field: string | null;
  message: string;
}

export interface ActivityScheduleRecord {
  id: string;
  name: string;
  duration: number;
  predecessors: string[];
  successors: string[];
  es: number;
  ef: number;
  ls: number;
  lf: number;
  tf: number;
  ff: number;
  critical: boolean;
}

export interface ComputationReport {
  block_id: string;
  block_version: string;
  contract_version: string;
  core_version: string;
  execution_outcome: ExecutionOutcome;
  input_validity: InputValidity;
  domain_evaluation: DomainEvaluation;
  status: AcpStatus;
  confidence: number | null;
  config_fingerprint: string | null;
  checks: CheckOutcome[];
  diagnostics: DiagnosticItem[];
  payload: Record<string, unknown> | null;
}

export interface SpuExecutionResult {
  spu: {
    domain_id: string;
    primitive_id: string;
    primitive_version: string;
    spu_diagnostics: DiagnosticItem[];
    spu_validation_passed: boolean;
    structural_model_id: string;
    structure_id: string;
    structure_type: string;
    visualization_kind: string;
  };
  report: ComputationReport;
}

export interface StructuralModelDescriptor {
  model_id: string;
  model_version: string;
  description: string;
  supported_structure_types: string[];
  capabilities: string[];
  supports_validation: boolean;
  supports_conversion: boolean;
}

export interface DomainDescriptor {
  domain_id: string;
  domain_name: string;
  version: string;
  description: string;
  primary_structure_types: string[];
}

export interface BlockSpec {
  id: string;
  domain: string;
  block_version: string;
  contract_version: string;
  kind: string;
  deterministic: boolean;
  stateless: boolean;
  units: Record<string, string>;
  input_schema_ref: string;
  config_schema_ref: string;
  output_schema_ref: string;
  failure_codes: string[];
  golden_vectors_ref: string | null;
  numeric_tolerance: { abs_tol: number; rel_tol: number } | null;
}

export interface PrimitiveDescriptor {
  primitive_id: string;
  primitive_version: string;
  domain_id: string;
  description: string;
  supported_structure_types: string[];
  required_capabilities: string[];
  acp_contract_version: string;
  uses_acp_safe_invoke: boolean;
  visualization_kind: string;
  block_spec: BlockSpec;
}

export interface SpuPassportResponse {
  framework: string;
  spu_core_version: string;
  acp_core_version: string;
  acp_contract_version: string;
  structural_models: StructuralModelDescriptor[];
  domains: DomainDescriptor[];
  primitives: PrimitiveDescriptor[];
}

export interface SpuExampleScenario {
  key: string;
  title: string;
  domain_id: string;
  summary: string;
  structural_model_id: string;
  primitive_id: string;
  structure: StructureModel;
  parameters: ParameterSpec[];
  constraints: ConstraintSpec[];
  config: Record<string, unknown>;
}

export interface SpuValidationResponse {
  valid: boolean;
  structural_model_id: string | null;
  primitive_id: string;
  diagnostics: DiagnosticItem[];
}

export interface TestSuiteResponse {
  spu_framework: {
    passed: boolean;
    tests_run: number;
    failures: Array<{ test: string; trace: string }>;
    errors: Array<{ test: string; trace: string }>;
    output: string;
  };
  core: {
    passed: boolean;
    output: string;
  };
  legacy_cpm: {
    passed: boolean;
    tests_run: number;
    output: string;
  } | null;
}
