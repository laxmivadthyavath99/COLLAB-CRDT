import { useEffect, useState } from "react";
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { RefreshCw, Download, BarChart3 } from "lucide-react";
import "./BenchmarkDashboard.css";

interface BenchmarkRun {
  id: string;
  environment: string;
  created_at: string;
  overall_f1: number;
  overall_precision: number;
  overall_recall: number;
  mean_latency_ms: number;
  p95_latency_ms: number;
  scenario_results?: Array<{
    scenario: string;
    precision: number;
    recall: number;
    f1: number;
    latency_ms: number;
  }>;
}

export function BenchmarkDashboard() {
  const [benchmarks, setBenchmarks] = useState<BenchmarkRun[]>([]);
  const [latest, setLatest] = useState<BenchmarkRun | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchBenchmarks = async () => {
      try {
        setLoading(true);
        const [latestRes, listRes] = await Promise.all([
          fetch("/api/benchmarks/latest"),
          fetch("/api/benchmarks/?limit=10"),
        ]);

        if (latestRes.ok) {
          setLatest(await latestRes.json());
        }
        if (listRes.ok) {
          setBenchmarks(await listRes.json());
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to fetch benchmarks");
      } finally {
        setLoading(false);
      }
    };

    fetchBenchmarks();
  }, []);

  const handleRunBenchmark = async () => {
    try {
      setLoading(true);
      const res = await fetch("/api/benchmarks/run?runs=50", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setLatest(data);
        // Refresh list
        const listRes = await fetch("/api/benchmarks/?limit=10");
        if (listRes.ok) {
          setBenchmarks(await listRes.json());
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run benchmark");
    } finally {
      setLoading(false);
    }
  };

  if (loading && !latest) {
    return <div className="dashboard-loading">Loading benchmarks…</div>;
  }

  const f1Data = benchmarks.map((b) => ({
    date: new Date(b.created_at).toLocaleDateString(),
    f1: b.overall_f1,
    precision: b.overall_precision,
    recall: b.overall_recall,
  }));

  const latencyData = benchmarks.map((b) => ({
    date: new Date(b.created_at).toLocaleDateString(),
    mean: b.mean_latency_ms,
    p95: b.p95_latency_ms,
  }));

  const metricsData = latest
    ? [
        { name: "Precision", value: (latest.overall_precision * 100).toFixed(1) },
        { name: "Recall", value: (latest.overall_recall * 100).toFixed(1) },
        { name: "F1", value: (latest.overall_f1 * 100).toFixed(1) },
      ]
    : [];

  const COLORS = ["#4A90E2", "#7B68EE", "#FF6B6B"];

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <div className="dashboard-title-section">
          <BarChart3 size={32} />
          <h1>Benchmark Dashboard</h1>
        </div>
        <button className="refresh-btn" onClick={handleRunBenchmark} disabled={loading}>
          <RefreshCw size={16} />
          {loading ? "Running…" : "Run Benchmarks"}
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {latest && (
        <div className="metrics-grid">
          <div className="metric-card">
            <div className="metric-label">F1 Score</div>
            <div className="metric-value">{(latest.overall_f1 * 100).toFixed(1)}%</div>
            <div className="metric-description">Overall detection accuracy</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Precision</div>
            <div className="metric-value">{(latest.overall_precision * 100).toFixed(1)}%</div>
            <div className="metric-description">True positives / all positives</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Recall</div>
            <div className="metric-value">{(latest.overall_recall * 100).toFixed(1)}%</div>
            <div className="metric-description">Conflicts found / actual</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Mean Latency</div>
            <div className="metric-value">{latest.mean_latency_ms.toFixed(2)}ms</div>
            <div className="metric-description">Average analysis time</div>
          </div>
        </div>
      )}

      <div className="charts-grid">
        {/* F1 Trend */}
        <div className="chart-card">
          <h3>Metrics Trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={f1Data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis domain={[0, 1]} />
              <Tooltip formatter={(v) => (v as number).toFixed(3)} />
              <Legend />
              <Line type="monotone" dataKey="f1" stroke="#4A90E2" name="F1" />
              <Line type="monotone" dataKey="precision" stroke="#7B68EE" name="Precision" />
              <Line type="monotone" dataKey="recall" stroke="#FF6B6B" name="Recall" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Latency Trend */}
        <div className="chart-card">
          <h3>Latency Trend (ms)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={latencyData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="mean" stroke="#4A90E2" name="Mean" />
              <Line type="monotone" dataKey="p95" stroke="#FF6B6B" name="P95" strokeDasharray="5 5" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Latest Metrics Pie */}
        {latest && (
          <div className="chart-card">
            <h3>Latest Metrics</h3>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={metricsData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label
                >
                  {COLORS.map((color, i) => (
                    <Cell key={`cell-${i}`} fill={color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Scenario Breakdown */}
        {latest?.scenario_results && (
          <div className="chart-card">
            <h3>Per-Scenario F1 Scores</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={latest.scenario_results}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="scenario" angle={-45} textAnchor="end" />
                <YAxis domain={[0, 1]} />
                <Tooltip />
                <Bar dataKey="f1" fill="#4A90E2" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Benchmark History Table */}
      <div className="history-card">
        <h3>Recent Runs</h3>
        <table className="history-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Environment</th>
              <th>F1 Score</th>
              <th>Precision</th>
              <th>Recall</th>
              <th>Mean Latency (ms)</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {benchmarks.map((b) => (
              <tr key={b.id}>
                <td>{new Date(b.created_at).toLocaleString()}</td>
                <td>{b.environment}</td>
                <td>{(b.overall_f1 * 100).toFixed(1)}%</td>
                <td>{(b.overall_precision * 100).toFixed(1)}%</td>
                <td>{(b.overall_recall * 100).toFixed(1)}%</td>
                <td>{b.mean_latency_ms.toFixed(2)}ms</td>
                <td>
                  <a href={`/api/benchmarks/detail/${b.id}`} className="detail-link">
                    View
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
