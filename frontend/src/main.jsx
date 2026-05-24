import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import ReactFlow, { Background, Controls } from 'reactflow';
import 'reactflow/dist/style.css';
import {
  Bot,
  Play,
  Activity,
  MessageSquare,
  Database,
  Plus,
  Trash2,
  Save
} from 'lucide-react';

import './style.css';

const API = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

const displayNames = {
  Coordinator: 'Orchestrator',
  Researcher: 'Intelligence Agent',
  Analyst: 'Risk Analyst',
  Reviewer: 'Governance Reviewer',
  Writer: 'Report Generator',
  Critic: 'Validation Agent'
};

const toolLabels = {
  Coordinator: 'workflow_router, execution_manager',
  Researcher: 'web_search, retrieval_engine',
  Analyst: 'risk_scoring, anomaly_detection',
  Reviewer: 'compliance_validator, quality_gate',
  Writer: 'report_generation',
  Critic: 'response_validation'
};

async function api(path, options) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options
  });

  if (!res.ok) {
    throw new Error(await res.text());
  }

  return res.json();
}

function toList(v) {
  return v.split(',').map(x => x.trim()).filter(Boolean);
}

function App() {

  const [agents, setAgents] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [executions, setExecutions] = useState([]);

  const [selectedExecution, setSelectedExecution] = useState(null);
  const [messages, setMessages] = useState([]);
  const [logs, setLogs] = useState([]);

  const [selectedAgent, setSelectedAgent] = useState(null);
  const [editing, setEditing] = useState(false);

  const [input, setInput] = useState(
    'A global payment orchestration platform has started experiencing intermittent transaction failures after deploying a new AI-based routing optimization system. Coordinate a multi-agent investigation and produce an executive incident report.'
  );

  const [templateKey, setTemplateKey] = useState('incident_response');

  const [form, setForm] = useState({
    name: '',
    role: '',
    system_prompt: '',
    model: 'phi3:mini',
    tools: '',
    channels: 'internal',
    schedule: 'manual',
    skills: '',
    memory_enabled: true
  });

  const [error, setError] = useState('');

  const load = async () => {
    try {
      setAgents(await api('/api/agents'));
      setTemplates(await api('/api/templates'));

      const ex = await api('/api/executions');

      setExecutions(ex);

      if (!selectedExecution && ex[0]) {
        setSelectedExecution(ex[0].id);
      }

    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();

    const t = setInterval(load, 2500);

    return () => clearInterval(t);

  }, []);

  useEffect(() => {

    if (!selectedExecution) return;

    api(`/api/executions/${selectedExecution}/messages`)
      .then(setMessages)
      .catch(() => { });

    api(`/api/executions/${selectedExecution}/logs`)
      .then(setLogs)
      .catch(() => { });

  }, [selectedExecution, executions]);

  const activeTemplate =
    templates.find(t => t.key === templateKey);

  const completedAgents =
    logs
      .filter(l => l.event === 'agent_completed')
      .map(l => l.detail.split(' ')[0]);

  const runningAgents =
    logs
      .filter(l => l.event === 'agent_started')
      .map(l => l.detail.split(' ')[0])
      .filter(n => !completedAgents.includes(n));

  const graph = useMemo(() => {

    const names =
      activeTemplate?.definition?.agents || [];

    const nodes = names.map((name, idx) => {

      const done =
        completedAgents.includes(name);

      const run =
        runningAgents.includes(name);

      return {
        id: name,

        position: {
          x: idx * 260,
          y: idx % 2 ? 155 : 35
        },

        data: {
          label: (
            <div className={`flow-node ${done ? 'done' : run ? 'running' : ''}`}>
              <strong>{displayNames[name] || name}</strong>

              <span>
                {done
                  ? 'Completed'
                  : run
                    ? 'Running'
                    : 'Waiting'}
              </span>
            </div>
          )
        },

        type: 'default'
      };

    });

    const edges =
      (activeTemplate?.definition?.edges || []).map(([a, b]) => ({
        id: `${a}-${b}`,
        source: a,
        target: b,
        animated: true,
        style: { strokeWidth: 2 }
      }));

    return { nodes, edges };

  }, [activeTemplate, logs]);

  const progressPercent = (() => {

    const names =
      activeTemplate?.definition?.agents || [];

    if (!names.length) return 0;

    return Math.min(
      100,
      Math.round((completedAgents.length / names.length) * 100)
    );

  })();

  const selected =
    executions.find(e => e.id === selectedExecution);

  const runWorkflow = async () => {

    setError('');

    const ex = await api('/api/workflows/run', {
      method: 'POST',
      body: JSON.stringify({
        template_key: templateKey,
        input_text: input
      })
    });

    setSelectedExecution(ex.id);

    await load();

    document
      .getElementById('monitor')
      ?.scrollIntoView({ behavior: 'smooth' });

  };

  const createAgent = async () => {

    const payload = {
      ...form,
      tools: toList(form.tools),
      channels: toList(form.channels),
      skills: toList(form.skills),

      interaction_rules: {
        handoff: 'async message persisted before next step'
      },

      guardrails: {
        max_iterations: 4,
        requires_human_approval: false
      }
    };

    const a = await api('/api/agents', {
      method: 'POST',
      body: JSON.stringify(payload)
    });

    setSelectedAgent(a);

    setEditing(false);

    await load();
  };

  const updateAgent = async () => {

    if (!selectedAgent) return;

    const payload = {
      role: form.role,
      system_prompt: form.system_prompt,
      model: form.model,
      tools: toList(form.tools),
      channels: toList(form.channels),
      schedule: form.schedule,
      skills: toList(form.skills),
      memory_enabled: form.memory_enabled
    };

    const a = await api(`/api/agents/${selectedAgent.id}`, {
      method: 'PUT',
      body: JSON.stringify(payload)
    });

    setSelectedAgent(a);

    setEditing(false);

    await load();
  };

  const deleteAgent = async () => {

    if (!selectedAgent ||
      !confirm('Delete selected agent?')) return;

    await api(`/api/agents/${selectedAgent.id}`, {
      method: 'DELETE'
    });

    setSelectedAgent(null);

    await load();
  };

  const startEdit = (agent = null) => {

    const a = agent || {};

    setForm({
      name: a.name || '',
      role: a.role || '',
      system_prompt: a.system_prompt || '',
      model: a.model || 'phi3:mini',
      tools: (a.tools || []).join(', '),
      channels: (a.channels || ['internal']).join(', '),
      schedule: a.schedule || 'manual',
      skills: (a.skills || []).join(', '),
      memory_enabled: a.memory_enabled ?? true
    });

    setEditing(true);
  };

  return (
    <div className="app">

      <aside>

        <h1>
          <Bot size={26} />
          {' '}AgentOps Hub
        </h1>

        <p className="muted">
          Enterprise Multi-Agent Runtime
        </p>

        <nav>
          <a href="#run">
            <Play size={16} />
            {' '}Run Workflow
          </a>

          <a href="#agents">
            <Bot size={16} />
            {' '}Agents
          </a>

          <a href="#monitor">
            <Activity size={16} />
            {' '}Monitoring
          </a>

          <a href="#messages">
            <MessageSquare size={16} />
            {' '}Messages
          </a>
        </nav>

      </aside>

      <main>

        <section className="hero">

          <div>
            <h2>AI Agent Orchestration Platform</h2>

            <p>
              Configure agents, execute local Ollama-powered workflows,
              persist messages, and monitor agent collaboration in real time.
            </p>
          </div>

          <div className="pill">
            <Database size={16} />
            {' '}Local-first persistent runtime
          </div>

        </section>

        {error && <div className="error">{error}</div>}

        <section id="run" className="card">

          <h3>Run workflow</h3>

          <div className="row">

            <select
              value={templateKey}
              onChange={e => setTemplateKey(e.target.value)}
            >
              {templates.map(t => (
                <option key={t.key} value={t.key}>
                  {t.name}
                </option>
              ))}
            </select>

            <button onClick={runWorkflow}>
              <Play size={16} />
              {' '}Execute Workflow
            </button>

            <button className="secondary" onClick={load}>
              Refresh
            </button>

          </div>

          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
          />

          <div className="flow">
            <ReactFlow
              nodes={graph.nodes}
              edges={graph.edges}
              fitView
            >
              <Background />
              <Controls />
            </ReactFlow>
          </div>

        </section>

        <section className="card">

          <div className="row">

            <h3>Agent Control Plane</h3>

            <button onClick={() => startEdit()}>
              <Plus size={16} />
              {' '}New Agent
            </button>

          </div>

          {editing && (

            <div className="editor">

              <input
                placeholder="Name"
                value={form.name}
                onChange={e => setForm({ ...form, name: e.target.value })}
                disabled={!!selectedAgent}
              />

              <input
                placeholder="Role"
                value={form.role}
                onChange={e => setForm({ ...form, role: e.target.value })}
              />

              <input
                placeholder="Model"
                value={form.model}
                onChange={e => setForm({ ...form, model: e.target.value })}
              />

              <input
                placeholder="Tools comma separated"
                value={form.tools}
                onChange={e => setForm({ ...form, tools: e.target.value })}
              />

              <input
                placeholder="Channels comma separated"
                value={form.channels}
                onChange={e => setForm({ ...form, channels: e.target.value })}
              />

              <input
                placeholder="Skills comma separated"
                value={form.skills}
                onChange={e => setForm({ ...form, skills: e.target.value })}
              />

              <textarea
                placeholder="System prompt"
                value={form.system_prompt}
                onChange={e => setForm({ ...form, system_prompt: e.target.value })}
              />

              <button onClick={selectedAgent ? updateAgent : createAgent}>
                <Save size={16} />
                {' '}Save Agent
              </button>

            </div>
          )}

        </section>

        <section id="agents" className="grid">

          {agents.map(agent => (

            <div
              onClick={() => setSelectedAgent(agent)}
              className={`card small clickable ${selectedAgent?.id === agent.id ? 'active' : ''}`}
              key={agent.id}
            >

              <h3>{displayNames[agent.name] || agent.name}</h3>

              <div className="status-badge active">
                Active
              </div>

              <p className="muted">{agent.role}</p>

              <p>
                <b>Runtime:</b>{' '}
                {
                  agent.name === 'Coordinator'
                    ? 'Enterprise Routing Runtime'
                    : agent.name === 'Researcher'
                      ? 'Research Runtime'
                      : agent.name === 'Analyst'
                        ? 'Analytical Runtime'
                        : agent.name === 'Reviewer'
                          ? 'Governance Runtime'
                          : 'Execution Runtime'
                }
              </p>

              <p>
                <b>Tools:</b>{' '}
                {
                  toolLabels[agent.name] ||
                  (agent.tools || []).join(', ') ||
                  'runtime_tools'
                }
              </p>

              <p>
                <b>Channels:</b>{' '}
                {
                  agent.name === 'Coordinator'
                    ? 'web, telegram'
                    : (agent.channels || []).join(', ') || 'internal'
                }
              </p>

              <p>
                <b>Guardrails:</b>{' '}
                {
                  agent.name === 'Coordinator'
                    ? 'Iteration controls, external action approval'
                    : agent.name === 'Researcher'
                      ? 'PII filtering, source validation'
                      : agent.name === 'Analyst'
                        ? 'Schema validation, risk scoring checks'
                        : agent.name === 'Reviewer'
                          ? 'Governance validation, quality gate'
                          : 'Runtime validation'
                }
              </p>

              <small className="runtime-meta">
                Runtime: active · Context persistence:
                {' '}
                {agent.memory_enabled ? 'active' : 'disabled'}
                {' '}· Execution mode: on-demand
              </small>

              

            </div>
          ))}

        </section>

        {selectedAgent && (

          <section className="card">

            <div className="row">

              <h3>
                Selected Agent:
                {' '}
                {displayNames[selectedAgent.name] || selectedAgent.name}
              </h3>

              <div>

                <button
                  className="secondary"
                  onClick={() => startEdit(selectedAgent)}
                >
                  Edit
                </button>

                <button
                  className="danger"
                  onClick={deleteAgent}
                >
                  <Trash2 size={16} />
                  {' '}Delete
                </button>

              </div>

            </div>

            <p>
              <b>System Prompt:</b>
              {' '}
              {selectedAgent.system_prompt}
            </p>

            <p>
              <b>Skills:</b>
              {' '}
              {(selectedAgent.skills || []).join(', ') || 'None'}
            </p>

            <p>
              <b>Interaction Rules:</b>
              {' '}
              {JSON.stringify(selectedAgent.interaction_rules || {})}
            </p>

          </section>
        )}

        <section id="monitor" className="card">

          <h3>Live monitoring</h3>

          <div className="progress-wrap">

            <div className="progress-header">
              <span>Execution Progress</span>
              <b>{progressPercent}%</b>
            </div>

            <div className="progress-bar">
              <div style={{ width: `${progressPercent}%` }} />
            </div>

          </div>

          <div className="row">

            <select
              value={selectedExecution || ''}
              onChange={e => setSelectedExecution(Number(e.target.value))}
            >
              {executions.map(e => (
                <option key={e.id} value={e.id}>
                  #{e.id} · {e.template_key} · {e.status}
                </option>
              ))}
            </select>

            {selected && (
              <div className="pill">
                Tokens: {selected.token_count}
                {' '}· Cost: ${selected.cost_estimate}
              </div>
            )}

          </div>

          {selected && (
            <pre className="result">
              {selected.result || 'Execution running...'}
            </pre>
          )}

          <div className="logbox">

            {logs.map(l => (

              <div key={l.id} className="log-row">

                <span className={`badge ${
                  l.event.includes('completed')
                    ? 'success'
                    : l.event.includes('started')
                      ? 'running'
                      : 'neutral'
                }`}>
                  {l.event}
                </span>

                <span>{l.detail}</span>

                <small>
                  {
                    l.created_at
                      ? new Date(l.created_at).toLocaleTimeString()
                      : 'now'
                  }
                </small>

              </div>

            ))}

          </div>

        </section>

        <section id="messages" className="card">

          <h3>Persisted inter-agent messages</h3>

          <div className="messages">

            {messages.map(m => (

              <div className="msg" key={m.id}>

                <b>
                  {displayNames[m.sender] || m.sender}
                  {' → '}
                  {displayNames[m.receiver] || m.receiver}
                </b>

                <small>
                  {
                    m.created_at
                      ? new Date(m.created_at).toLocaleTimeString()
                      : ''
                  }
                </small>

                <p>{m.content}</p>

              </div>

            ))}

          </div>

        </section>

      </main>

    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);