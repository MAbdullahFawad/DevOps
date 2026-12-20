import {percent} from '../metrics';
import { Component, OnInit, OnDestroy, AfterViewInit, ElementRef, ViewChild, inject, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';

type Flow = Record<string, string | number | null>;

type PredictResult = {
  predicted_attack_type: string;
  confidence: number;
  class_probabilities: Record<string, number>;
  model_name: string;
  disclaimer: string;
};

type Schema = {
  required_inputs: string[];
  numeric_inputs: string[];
  model_name?: string;
  classes?: string[];
};

type BenchmarkRow = Record<string, string>;

const TRAFFIC_FIELDS = ['duration', 'src_bytes', 'dst_bytes', 'src_pkts', 'dst_pkts'];
const CONN_FIELDS = ['proto', 'service', 'conn_state', 'src_port', 'dst_port'];
const CORE_FIELDS = [...TRAFFIC_FIELDS, ...CONN_FIELDS];

const FIELD_LABELS: Record<string, string> = {
  duration: 'Duration', src_bytes: 'Source bytes', dst_bytes: 'Destination bytes',
  src_pkts: 'Source packets', dst_pkts: 'Destination packets', proto: 'Protocol',
  service: 'Service', conn_state: 'Connection state', src_port: 'Source port',
  dst_port: 'Destination port', dns_qtype: 'DNS query type', http_status_code: 'HTTP status',
};
const FIELD_HINTS: Record<string, string> = {
  duration: 'seconds', src_bytes: 'bytes', dst_bytes: 'bytes', src_pkts: 'packets',
  dst_pkts: 'packets', proto: 'tcp / udp / icmp', service: 'application protocol',
  conn_state: 'connection summary', src_port: '0–65535', dst_port: '0–65535',
};
const PROTO_OPTIONS = ['tcp', 'udp', 'icmp'];
const CONN_OPTIONS = ['SF', 'REJ', 'S0', 'RSTO', 'OTH', 'RSTR', 'SH'];
const SERVICE_OPTIONS = ['-', 'http', 'dns', 'ssl', 'ssh', 'dhcp', 'ftp', 'smtp'];
const FALLBACK_CLASSES = ['normal', 'backdoor', 'ddos', 'dos', 'injection', 'mitm', 'password', 'ransomware', 'scanning','xss'];

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule],
  changeDetection: ChangeDetectionStrategy.Eager,
  templateUrl: './app.component.html',
  styleUrl: './app.component.css',
})
export class AppComponent implements OnInit, AfterViewInit, OnDestroy {
  private readonly http = inject(HttpClient);
  readonly staticSite = location.hostname.endsWith('.github.io');

  checking = !this.staticSite;
  apiOnline = false;
  ready = false;
  modelName = '';
  classNames: string[] = [];

  requiredInputs: string[] = [];
  numericInputs: string[] = [];
  busy = false;
  loadingSample = false;
  error = '';
  notice = '';

  flow: Flow = {};
  result: PredictResult | null = null;

  benchmark: { multiclass: BenchmarkRow[]; binary: BenchmarkRow[] } = { multiclass: [], binary: [] };
  leaderboardMetric = 'Macro-F1';

  @ViewChild('netCanvas') netCanvas?: ElementRef<HTMLCanvasElement>;

  private rafId = 0;
  private observer?: IntersectionObserver;
  private nodes: { x: number; y: number; vx: number; vy: number; r: number; hue: number }[] = [];

  ngOnInit(): void {
    if (this.staticSite) { this.loadBenchmark(); return; }
    this.http.get<{ model_ready: boolean; model_name: string | null }>('/api/health').subscribe({
      next: (health) => {
        this.apiOnline = true;
        this.ready = health.model_ready;
        this.modelName = health.model_name ?? '';
        this.checking = false;
        if (this.ready) this.loadSchema();
        this.loadBenchmark();
      },
      error: () => { this.apiOnline = false; this.checking = false; this.loadBenchmark(); },
    });
  }

  private loadSchema(): void {
    this.http.get<Schema>('/api/schema').subscribe({
      next: (schema) => {
        this.requiredInputs = schema.required_inputs ?? [];
        this.numericInputs = schema.numeric_inputs ?? [];
        this.modelName = schema.model_name ?? this.modelName;
        this.classNames = schema.classes ?? [];
        this.flow = this.blankFlow();
      },
      error: () => { this.error = 'Model schema unavailable. Restart the API and check the model bundle.'; },
    });
  }

  ngAfterViewInit(): void {
    this.initNetViz();
    this.initReveal();
  }

  ngOnDestroy(): void {
    cancelAnimationFrame(this.rafId);
    this.observer?.disconnect();
  }

  private initReveal(): void {
    this.observer = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) { e.target.classList.add('in'); this.observer?.unobserve(e.target); }
      }
    }, { threshold: 0.12 });
    document.querySelectorAll('.reveal').forEach((el) => this.observer!.observe(el));
  }

  private initNetViz(): void {
    const canvas = this.netCanvas?.nativeElement;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const resize = () => {
      canvas.width = canvas.clientWidth * dpr;
      canvas.height = canvas.clientHeight * dpr;
    };
    resize();
    window.addEventListener('resize', resize);

    const COUNT = 64;
    this.nodes = Array.from({ length: COUNT }, () => ({
      x: Math.random(), y: Math.random(),
      vx: (Math.random() - 0.5) * 0.00045, vy: (Math.random() - 0.5) * 0.00045,
      r: 0.8 + Math.random() * 1.8,
      hue: Math.random() < 0.22 ? 24 : 210, // mostly cool, some attack-orange
    }));

    const draw = () => {
      const w = canvas.width, h = canvas.height;
      ctx.clearRect(0, 0, w, h);
      const LINK = 0.16 * Math.min(w, h);
      for (const n of this.nodes) {
        n.x += n.vx; n.y += n.vy;
        if (n.x < -0.05) n.x = 1.05; if (n.x > 1.05) n.x = -0.05;
        if (n.y < -0.05) n.y = 1.05; if (n.y > 1.05) n.y = -0.05;
      }
      ctx.lineWidth = dpr;
      for (let i = 0; i < this.nodes.length; i++) {
        for (let j = i + 1; j < this.nodes.length; j++) {
          const a = this.nodes[i], b = this.nodes[j];
          const dx = (a.x - b.x) * w, dy = (a.y - b.y) * h;
          const d = Math.hypot(dx, dy);
          if (d < LINK) {
            const alpha = (1 - d / LINK) * 0.28;
            const warm = a.hue === 24 || b.hue === 24;
            ctx.strokeStyle = warm
              ? `rgba(74,245,204,${alpha})`
              : `rgba(110,160,255,${alpha * 0.8})`;
            ctx.beginPath(); ctx.moveTo(a.x * w, a.y * h); ctx.lineTo(b.x * w, b.y * h); ctx.stroke();
          }
        }
      }
      for (const n of this.nodes) {
        ctx.fillStyle = n.hue === 24 ? 'rgba(74,245,204,0.9)' : 'rgba(140,180,255,0.75)';
        ctx.beginPath();
        ctx.arc(n.x * w, n.y * h, n.r * dpr, 0, Math.PI * 2);
        ctx.fill();
      }
      this.rafId = requestAnimationFrame(draw);
    };
    draw();
  }

  private loadBenchmark(): void {
    this.http.get<{ multiclass: BenchmarkRow[]; binary: BenchmarkRow[] }>(this.staticSite ? 'results.json' : '/api/results').subscribe({
      next: (data) => { this.benchmark = data; },
      error: () => { /* results are optional */ },
    });
  }

  blankFlow(): Flow {
    const f: Flow = {};
    for (const field of this.requiredInputs) f[field] = this.isNumeric(field) ? null : '';
    return f;
  }

  get trafficFields(): string[] { return TRAFFIC_FIELDS.filter((f) => this.requiredInputs.includes(f)); }
  get connFields(): string[] { return CONN_FIELDS.filter((f) => this.requiredInputs.includes(f)); }
  get advancedFields(): string[] { return this.requiredInputs.filter((f) => !CORE_FIELDS.includes(f)); }

  isNumeric(field: string): boolean { return this.numericInputs.includes(field); }

  label(field: string): string {
    return FIELD_LABELS[field] ?? field.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
  }
  hint(field: string): string { return FIELD_HINTS[field] ?? (this.isNumeric(field) ? 'numeric' : 'text'); }
  options(field: string): string[] | null {
    if (field === 'proto') return PROTO_OPTIONS;
    if (field === 'conn_state') return CONN_OPTIONS;
    if (field === 'service') return SERVICE_OPTIONS;
    return null;
  }
  trackByField(_: number, field: string): string { return field; }

  loadSample(): void {
    this.loadingSample = true;
    this.error = '';
    this.notice = '';
    this.http.get<Flow>('/api/sample').subscribe({
      next: (record) => {
        const merged = this.blankFlow();
        for (const field of this.requiredInputs) {
          const v = record[field];
          merged[field] = v === undefined || v === null ? merged[field] : v;
        }
        this.flow = merged;
        this.loadingSample = false;
        this.notice = 'Benchmark sample loaded — hit Analyze flow.';
      },
      error: (res) => {
        this.loadingSample = false;
        this.error = res.error?.detail || 'Sample record not found. Run the research notebook first.';
      },
    });
  }

  clearForm(): void {
    this.flow = this.blankFlow();
    this.result = null;
    this.error = '';
    this.notice = '';
  }

  submit(): void {
    this.busy = true;
    this.error = '';
    this.notice = '';
    this.result = null;
    this.http.post<PredictResult>('/api/predict', this.flow).subscribe({
      next: (result) => { this.result = result; this.busy = false; },
      error: (response) => {
        this.error = response.error?.detail || response.error?.error || 'Inference service unreachable.';
        this.busy = false;
      },
    });
  }

  get confidence(): number { return this.result ? Math.round(this.result.confidence * 100) : 0; }
  get isBenign(): boolean { return (this.result?.predicted_attack_type ?? '').toLowerCase() === 'normal'; }
  get sortedProbabilities(): [string, number][] {
    return Object.entries(this.result?.class_probabilities ?? {}).sort((a, b) => b[1] - a[1]);
  }

  get leaderboard(): { name: string; value: number; trainTime: number }[] {
    const rows = this.benchmark.multiclass;
    if (!rows.length) return [];
    const metric = this.leaderboardMetric;
    return rows
      .map((r) => ({
        name: r['Model'] ?? '',
        value: parseFloat(r[metric] ?? '0') || 0,
        trainTime: parseFloat(r['Train Time (s)'] ?? '0') || 0,
      }))
      .sort((a, b) => b.value - a.value)
      .slice(0, 8);
  }

  get leaderboardMax(): number {
    return Math.max(...this.leaderboard.map((r) => r.value), 0.0001);
  }

  barWidth(value: number): number {
    return Math.max(2, (value / this.leaderboardMax) * 100);
  }

  fmtPct(v: number): string { return percent(v); }

  get taxonomy(): string[] { return this.classNames.length ? this.classNames : FALLBACK_CLASSES; }
}
