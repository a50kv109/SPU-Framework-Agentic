import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import express from 'express';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT) || 3000;

const SPU_PYTHONPATH = [
  path.join(__dirname, 'acp-core', 'src'),
  path.join(__dirname, 'spu', 'spu-core', 'src'),
  path.join(__dirname, 'spu', 'spu-structural-dag', 'src'),
  path.join(__dirname, 'spu', 'spu-examples', 'cpm-scheduling', 'src'),
  path.join(__dirname, 'spu', 'spu-examples', 'simple-structure', 'src'),
  path.join(__dirname, 'spu', 'spu-examples', 'custom-primitive', 'src'),
].join(path.delimiter);

const LEGACY_PYTHONPATH = [
  path.join(__dirname, 'acp-core', 'src'),
  path.join(__dirname, 'acp-spu', 'src'),
].join(path.delimiter);

interface PythonResult {
  code: number;
  stdout: string;
  stderr: string;
}

function runPythonScript(
  args: string[],
  pythonPath: string,
  stdinJson?: string
): Promise<PythonResult> {
  return new Promise((resolve, reject) => {
    const child = spawn('python3', ['-B', ...args], {
      cwd: __dirname,
      env: {
        ...process.env,
        PYTHONPATH: pythonPath,
      },
      stdio: ['pipe', 'pipe', 'pipe'],
    });

    let stdout = '';
    let stderr = '';
    const timer = setTimeout(() => {
      child.kill('SIGKILL');
      reject(new Error('Python SPU execution timed out'));
    }, 10000);

    child.stdout.on('data', (chunk: Buffer) => {
      stdout += chunk.toString('utf-8');
    });
    child.stderr.on('data', (chunk: Buffer) => {
      stderr += chunk.toString('utf-8');
    });
    child.on('error', (err) => {
      clearTimeout(timer);
      reject(err);
    });
    child.on('close', (code) => {
      clearTimeout(timer);
      resolve({ code: code ?? 1, stdout, stderr });
    });

    if (stdinJson !== undefined) {
      child.stdin.write(stdinJson);
    }
    child.stdin.end();
  });
}

function runSpuWorkbench(args: string[], stdinJson?: string): Promise<PythonResult> {
  const scriptPath = path.join(__dirname, 'spu', 'spu_workbench.py');
  return runPythonScript([scriptPath, ...args], SPU_PYTHONPATH, stdinJson);
}

function getExamples() {
  const rotorPath = path.join(
    __dirname,
    'spu',
    'spu-examples',
    'cpm-scheduling',
    'examples',
    'rotor_manufacturing.json'
  );
  const rotorRaw = JSON.parse(fs.readFileSync(rotorPath, 'utf-8')) as {
    project_id: string;
    unit: string;
    activities: Array<{
      id: string;
      name: string;
      duration: number;
      predecessors: string[];
    }>;
  };

  const rotorRelationships: Array<{
    id: string;
    kind: string;
    source_id: string;
    target_id: string;
    attributes: Record<string, unknown>;
  }> = [];
  let relIdx = 1;
  for (const act of rotorRaw.activities) {
    for (const pred of act.predecessors) {
      rotorRelationships.push({
        id: `R${relIdx++}`,
        kind: 'precedes',
        source_id: pred,
        target_id: act.id,
        attributes: {},
      });
    }
  }

  return [
    {
      key: 'spu-001',
      title: 'Industrial SPU · SPU-001 Rotor Manufacturing',
      domain_id: 'industrial',
      summary: 'CPM scheduling on directed_graph · 5 elements · Critical path A → B → D → E (11 days)',
      structural_model_id: 'structural.dag',
      primitive_id: 'spu.cpm_schedule',
      structure: {
        structure_id: rotorRaw.project_id,
        structure_type: 'directed_graph',
        schema_version: '0.2.0',
        elements: rotorRaw.activities.map((a) => ({
          id: a.id,
          kind: 'activity',
          label: a.name,
          attributes: { duration: a.duration },
        })),
        relationships: rotorRelationships,
        metadata: { unit: rotorRaw.unit },
      },
      parameters: [{ name: 'unit', value: rotorRaw.unit, data_type: 'string', unit: null }],
      constraints: [
        {
          constraint_id: 'C-FINISH-TO-START',
          kind: 'precedence_fs',
          target_ids: ['A', 'E'],
          expression: { type: 'acyclic_dag' },
          severity: 'ERROR',
        },
      ],
      config: { allow_disconnected: true, float_tol: 1e-9, max_critical_paths: 64 },
    },
    {
      key: 'simple-system',
      title: 'Generic · Plant Control Loop (Non-CPM)',
      domain_id: 'generic',
      summary: 'Domain-neutral entity_relation structure · No durations or predecessors · simple.structure_summary',
      structural_model_id: 'structural.entity_relation',
      primitive_id: 'simple.structure_summary',
      structure: {
        structure_id: 'PLANT-LOOP-01',
        structure_type: 'entity_relation',
        schema_version: '0.2.0',
        elements: [
          { id: 'S1', kind: 'sensor', label: 'Thermal Sensor', attributes: { range_c: 450 } },
          { id: 'C1', kind: 'controller', label: 'PID Controller', attributes: { loop_hz: 50 } },
          { id: 'V1', kind: 'actuator', label: 'Control Valve', attributes: { diameter_mm: 40 } },
          { id: 'M1', kind: 'monitor', label: 'Telemetry Logger', attributes: { owner: 'ops' } },
        ],
        relationships: [
          { id: 'L1', kind: 'measures', source_id: 'S1', target_id: 'C1', attributes: { protocol: '4-20mA' } },
          { id: 'L2', kind: 'actuates', source_id: 'C1', target_id: 'V1', attributes: { protocol: 'PWM' } },
          { id: 'L3', kind: 'observes', source_id: 'M1', target_id: 'C1', attributes: {} },
        ],
        metadata: { domain: 'generic' },
      },
      parameters: [{ name: 'sampling_rate', value: 50, data_type: 'integer', unit: 'Hz' }],
      constraints: [
        {
          constraint_id: 'C-SENSOR-LINK',
          kind: 'connectivity',
          target_ids: ['S1', 'C1'],
          expression: { required: true },
          severity: 'WARNING',
        },
      ],
      config: {},
    },
    {
      key: 'digital-workflow',
      title: 'Digital SPU · Multi-Agent Verification Pipeline',
      domain_id: 'digital',
      summary: 'workflow_graph structure · Entry/exit & handoff validation · digital.workflow_check',
      structural_model_id: 'structural.entity_relation',
      primitive_id: 'digital.workflow_check',
      structure: {
        structure_id: 'DIGITAL-WF-01',
        structure_type: 'workflow_graph',
        schema_version: '0.2.0',
        elements: [
          { id: 'INGEST', kind: 'agent', label: 'Requirement Parser', attributes: { role: 'intake' } },
          { id: 'MODEL', kind: 'agent', label: 'Structure Builder', attributes: { role: 'structuring' } },
          { id: 'EVAL', kind: 'tool', label: 'ACP Deterministic Check', attributes: { role: 'verifier' } },
          { id: 'EMIT', kind: 'agent', label: 'Report Publisher', attributes: { role: 'output' } },
        ],
        relationships: [
          { id: 'H1', kind: 'handoff', source_id: 'INGEST', target_id: 'MODEL', attributes: {} },
          { id: 'H2', kind: 'handoff', source_id: 'MODEL', target_id: 'EVAL', attributes: {} },
          { id: 'H3', kind: 'handoff', source_id: 'EVAL', target_id: 'EMIT', attributes: {} },
        ],
        metadata: { domain: 'digital' },
      },
      parameters: [{ name: 'strict_entry_exit', value: true, data_type: 'boolean', unit: null }],
      constraints: [],
      config: {},
    },
    {
      key: 'custom-audit',
      title: 'Custom Extension · Element Ownership Audit',
      domain_id: 'custom',
      summary: 'Demonstrates developer extension custom.attribute_audit on generic_structure',
      structural_model_id: 'structural.entity_relation',
      primitive_id: 'custom.attribute_audit',
      structure: {
        structure_id: 'AUDIT-01',
        structure_type: 'generic_structure',
        schema_version: '0.2.0',
        elements: [
          { id: 'MOD-1', kind: 'module', label: 'SPU Core', attributes: { owner: 'platform-team' } },
          { id: 'MOD-2', kind: 'module', label: 'DAG Adapter', attributes: { owner: 'architecture-team' } },
          { id: 'MOD-3', kind: 'module', label: 'Unassigned Draft', attributes: {} },
        ],
        relationships: [
          { id: 'D1', kind: 'depends_on', source_id: 'MOD-2', target_id: 'MOD-1', attributes: {} },
          { id: 'D2', kind: 'depends_on', source_id: 'MOD-3', target_id: 'MOD-2', attributes: {} },
        ],
        metadata: {},
      },
      parameters: [{ name: 'required_attribute', value: 'owner', data_type: 'string', unit: null }],
      constraints: [],
      config: {},
    },
    {
      key: 'cpm-cycle',
      title: 'Industrial SPU · Cyclic Dependency Trap',
      domain_id: 'industrial',
      summary: 'Intentional cycle B → C → D → B · Blocked before CPM with VIOLATION status',
      structural_model_id: 'structural.dag',
      primitive_id: 'spu.cpm_schedule',
      structure: {
        structure_id: 'SPU-CYCLE-TRAP',
        structure_type: 'directed_graph',
        schema_version: '0.2.0',
        elements: [
          { id: 'A', kind: 'activity', label: 'Initial Spec', attributes: { duration: 2 } },
          { id: 'B', kind: 'activity', label: 'Tooling Design', attributes: { duration: 3 } },
          { id: 'C', kind: 'activity', label: 'Fixture Build', attributes: { duration: 4 } },
          { id: 'D', kind: 'activity', label: 'Tolerance Audit', attributes: { duration: 2 } },
        ],
        relationships: [
          { id: 'R1', kind: 'precedes', source_id: 'A', target_id: 'B', attributes: {} },
          { id: 'R2', kind: 'precedes', source_id: 'B', target_id: 'C', attributes: {} },
          { id: 'R3', kind: 'precedes', source_id: 'C', target_id: 'D', attributes: {} },
          { id: 'R4', kind: 'precedes', source_id: 'D', target_id: 'B', attributes: {} },
        ],
        metadata: { unit: 'day' },
      },
      parameters: [{ name: 'unit', value: 'day', data_type: 'string', unit: null }],
      constraints: [],
      config: { allow_disconnected: true, float_tol: 1e-9, max_critical_paths: 64 },
    },
  ];
}

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '1mb' }));
  app.use(
    (err: unknown, _req: express.Request, res: express.Response, next: express.NextFunction) => {
      if (err instanceof SyntaxError && 'body' in err) {
        res.status(400).json({ error: `Malformed JSON request body: ${err.message}` });
        return;
      }
      next(err);
    }
  );

  // SPU Framework 0.2.0 endpoints
  app.get('/api/spu/passport', async (_req, res) => {
    try {
      const result = await runSpuWorkbench(['passport']);
      if (result.code !== 0) {
        res.status(500).json({ error: result.stderr || 'Failed to inspect SPU passport' });
        return;
      }
      res.json(JSON.parse(result.stdout));
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Passport lookup failed' });
    }
  });

  app.get('/api/spu/structural-models', async (_req, res) => {
    try {
      const result = await runSpuWorkbench(['structural-models']);
      if (result.code !== 0) {
        res.status(500).json({ error: result.stderr || 'Failed to list structural models' });
        return;
      }
      res.json(JSON.parse(result.stdout));
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Model lookup failed' });
    }
  });

  app.get('/api/spu/primitives', async (_req, res) => {
    try {
      const result = await runSpuWorkbench(['primitives']);
      if (result.code !== 0) {
        res.status(500).json({ error: result.stderr || 'Failed to list primitives' });
        return;
      }
      res.json(JSON.parse(result.stdout));
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Primitive lookup failed' });
    }
  });

  app.post('/api/spu/validate', async (req, res) => {
    try {
      const result = await runSpuWorkbench(['validate'], JSON.stringify(req.body ?? {}));
      if (result.code !== 0) {
        res.status(400).json({ error: result.stderr || result.stdout || 'Validation failed' });
        return;
      }
      res.json(JSON.parse(result.stdout));
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Validation error' });
    }
  });

  app.post('/api/spu/execute', async (req, res) => {
    try {
      const result = await runSpuWorkbench(['execute'], JSON.stringify(req.body ?? {}));
      if (result.code !== 0) {
        res.status(400).json({ error: result.stderr || result.stdout || 'Execution failed' });
        return;
      }
      res.json(JSON.parse(result.stdout));
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Execution error' });
    }
  });

  app.get('/api/spu/examples', (_req, res) => {
    try {
      res.json({ examples: getExamples() });
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Failed to load examples' });
    }
  });

  // Backward-compatible legacy CPM endpoint
  app.post('/api/spu/evaluate', async (req, res) => {
    try {
      const result = await runPythonScript(
        ['-m', 'acp_spu.cli', 'evaluate'],
        LEGACY_PYTHONPATH,
        JSON.stringify(req.body ?? {})
      );
      if (result.code !== 0) {
        res.status(400).json({ error: result.stderr || result.stdout || 'Evaluation failed' });
        return;
      }
      res.json(JSON.parse(result.stdout));
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Evaluation error' });
    }
  });

  app.post('/api/spu/run-tests', async (_req, res) => {
    try {
      const [spuRes, coreRes, legacyRes] = await Promise.all([
        runSpuWorkbench(['test']),
        runPythonScript(
          ['-m', 'unittest', 'discover', '-s', path.join(__dirname, 'acp-core', 'tests'), '-v'],
          path.join(__dirname, 'acp-core', 'src')
        ),
        runPythonScript(['-m', 'acp_spu.cli', 'test'], LEGACY_PYTHONPATH),
      ]);

      if (!spuRes.stdout.trim()) {
        res.status(500).json({ error: spuRes.stderr || 'SPU test runner produced no output' });
        return;
      }

      res.json({
        spu_framework: JSON.parse(spuRes.stdout),
        core: {
          passed: coreRes.code === 0,
          output: (coreRes.stdout + '\n' + coreRes.stderr).trim(),
        },
        legacy_cpm: legacyRes.stdout.trim() ? JSON.parse(legacyRes.stdout) : null,
      });
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Test execution failed' });
    }
  });

  if (process.env.NODE_ENV !== 'production') {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.join(__dirname, 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`SPU Framework 0.2.0 Workbench listening on http://0.0.0.0:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
