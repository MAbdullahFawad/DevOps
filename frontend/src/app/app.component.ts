import { percent } from "../metrics";
import {
  Component,
  OnInit,
  inject,
  ChangeDetectionStrategy,
} from "@angular/core";
import { CommonModule } from "@angular/common";
import { HttpClient } from "@angular/common/http";
import { FormsModule } from "@angular/forms";

type Flow = Record<string, string | number | null>;

type PredictResult = {
  predicted_attack_type: string;
  confidence: number;
  class_probabilities: Record<string, number>;
  model_name: string;
  token?: string;
  disclaimer: string;
};

type Schema = {
  required_inputs: string[];
  numeric_inputs: string[];
  model_name?: string;
  classes?: string[];
};

type BenchmarkRow = Record<string, string>;

const TRAFFIC_FIELDS = [
  "duration",
  "src_bytes",
  "dst_bytes",
  "src_pkts",
  "dst_pkts",
];
const CONN_FIELDS = ["proto", "service", "conn_state", "src_port", "dst_port"];
const CORE_FIELDS = [...TRAFFIC_FIELDS, ...CONN_FIELDS];

const FIELD_LABELS: Record<string, string> = {
  duration: "Duration",
  src_bytes: "Source bytes",
  dst_bytes: "Destination bytes",
  src_pkts: "Source packets",
  dst_pkts: "Destination packets",
  proto: "Protocol",
  service: "Service",
  conn_state: "Connection state",
  src_port: "Source port",
  dst_port: "Destination port",
  dns_qtype: "DNS query type",
  http_status_code: "HTTP status",
};
const FIELD_HINTS: Record<string, string> = {
  duration: "seconds",
  src_bytes: "bytes",
  dst_bytes: "bytes",
  src_pkts: "packets",
  dst_pkts: "packets",
  proto: "tcp / udp / icmp",
  service: "application protocol",
  conn_state: "connection summary",
  src_port: "0–65535",
  dst_port: "0–65535",
};
const PROTO_OPTIONS = ["tcp", "udp", "icmp"];
const CONN_OPTIONS = ["SF", "REJ", "S0", "RSTO", "OTH", "RSTR", "SH"];
const SERVICE_OPTIONS = [
  "-",
  "http",
  "dns",
  "ssl",
  "ssh",
  "dhcp",
  "ftp",
  "smtp",
];
const FALLBACK_CLASSES = [
  "normal",
  "backdoor",
  "ddos",
  "dos",
  "injection",
  "mitm",
  "password",
  "ransomware",
  "scanning",
  "xss",
];

@Component({
  selector: "app-root",
  standalone: true,
  imports: [CommonModule, FormsModule],
  changeDetection: ChangeDetectionStrategy.Eager,
  templateUrl: "./app.component.html",
  styleUrl: "./app.component.css",
})
export class AppComponent implements OnInit {
  private readonly http = inject(HttpClient);
  readonly staticSite = location.hostname.endsWith(".github.io");

  checking = !this.staticSite;
  apiOnline = false;
  ready = false;
  modelName = "";
  classNames: string[] = [];

  requiredInputs: string[] = [];
  numericInputs: string[] = [];
  busy = false;
  loadingSample = false;
  error = "";
  notice = "";

  flow: Flow = {};
  result: PredictResult | null = null;

  benchmark: { multiclass: BenchmarkRow[]; binary: BenchmarkRow[] } = {
    multiclass: [],
    binary: [],
  };
  leaderboardMetric = "Macro-F1";

  readonly accounts = !this.staticSite && (location.protocol === 'https:' || location.origin === 'http://localhost:4200');
  user = '';
  username = '';
  secret = '';
  message = '';
  records: {id:number;label:string;created:string;score:number}[] = [];
  detail: PredictResult | null = null;
  saved = false;
  auth(action: 'login'|'register'|'logout') {
    this.message = '';
    this.http.post<{user?:string}>('/api/'+action, action==='logout' ? {} :
      {username:this.username,password:this.secret}).subscribe({
      next: data => {
        this.secret = this.username = '';
        this.user = data.user || '';
        this.records = [];
        this.detail = null;
        this.clearForm();
        if(this.user) this.listRuns();
      },
      error: e => this.message = e.error?.error || 'Please try again.'
    });
  }
  listRuns() {
    this.http.get<typeof this.records>('/api/records').subscribe({
      next: rows => this.records = rows,
      error: () => { this.user=''; this.records=[]; this.detail=null; }
    });
  }
  saveRun() {
    this.http.post('/api/records', {token:this.result?.token}).subscribe({
      next: () => {this.saved=true;this.listRuns();this.notice='Result saved to your notebook.';},
      error: () => this.error='Sign in and analyze this flow again.'
    });
  }
  viewRun(id:number) {
    this.http.get<PredictResult>('/api/records/'+id).subscribe({
      next: data => this.detail = data,
      error: () => this.message='Record unavailable. Sign in again.'
    });
  }
  ngOnInit(): void {
    if(this.accounts) this.http.get<{user:string}>('/api/session').subscribe({
      next: data => {this.user=data.user || ''; if(this.user) this.listRuns();},
      error: () => this.message='Notebook unavailable.'
    });
    if (this.staticSite) {
      this.loadBenchmark();
      return;
    }
    this.http
      .get<{ model_ready: boolean; model_name: string | null }>("/api/health")
      .subscribe({
        next: (health) => {
          this.apiOnline = true;
          this.ready = false;
          this.modelName = health.model_name ?? "";
          this.checking = false;
          if (health.model_ready) {
            this.checking = true;
            this.loadSchema();
          }
          this.loadBenchmark();
        },
        error: () => {
          this.apiOnline = false;
          this.checking = false;
          this.loadBenchmark();
        },
      });
  }

  private loadSchema(): void {
    this.http.get<Schema>("/api/schema").subscribe({
      next: (schema) => {
        this.ready = true;
        this.checking = false;
        this.requiredInputs = schema.required_inputs ?? [];
        this.numericInputs = schema.numeric_inputs ?? [];
        this.modelName = schema.model_name ?? this.modelName;
        this.classNames = schema.classes ?? [];
        this.flow = this.blankFlow();
      },
      error: () => {
        this.checking = false;
        this.error =
          "Model schema unavailable. Restart the API and check the model bundle.";
      },
    });
  }

  private loadBenchmark(): void {
    this.http
      .get<{
        multiclass: BenchmarkRow[];
        binary: BenchmarkRow[];
      }>(this.staticSite ? "results.json" : "/api/results")
      .subscribe({
        next: (data) => {
          this.benchmark = data;
        },
        error: () => {
          /* results are optional */
        },
      });
  }

  blankFlow(): Flow {
    const f: Flow = {};
    for (const field of this.requiredInputs)
      f[field] = this.isNumeric(field) ? null : "";
    return f;
  }

  get trafficFields(): string[] {
    return TRAFFIC_FIELDS.filter((f) => this.requiredInputs.includes(f));
  }
  get connFields(): string[] {
    return CONN_FIELDS.filter((f) => this.requiredInputs.includes(f));
  }
  get advancedFields(): string[] {
    return this.requiredInputs.filter((f) => !CORE_FIELDS.includes(f));
  }

  isNumeric(field: string): boolean {
    return this.numericInputs.includes(field);
  }

  label(field: string): string {
    return (
      FIELD_LABELS[field] ??
      field.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
    );
  }
  hint(field: string): string {
    return FIELD_HINTS[field] ?? (this.isNumeric(field) ? "numeric" : "text");
  }
  options(field: string): string[] | null {
    if (field === "proto") return PROTO_OPTIONS;
    if (field === "conn_state") return CONN_OPTIONS;
    if (field === "service") return SERVICE_OPTIONS;
    return null;
  }
  trackByField(_: number, field: string): string {
    return field;
  }

  loadSample(): void {
    this.clearForm();
    this.loadingSample = true;
    this.error = "";
    this.notice = "";
    this.http.get<Flow>("/api/sample").subscribe({
      next: (record) => {
        const merged = this.blankFlow();
        for (const field of this.requiredInputs) {
          const v = record[field];
          merged[field] = v === undefined || v === null ? merged[field] : v;
        }
        this.flow = merged;
        this.loadingSample = false;
        this.notice = "Benchmark sample loaded. Ready to analyze.";
      },
      error: (res) => {
        this.loadingSample = false;
        this.error =
          res.error?.detail ||
          "Sample record not found. Run the research notebook first.";
      },
    });
  }

  clearForm(): void {
    this.flow = this.blankFlow();
    this.result = null;
    this.error = "";
    this.notice = "";
  }

  submit(): void {
    if (!this.ready || this.busy || this.loadingSample) return;
    this.busy = true;
    this.error = "";
    this.notice = "";
    this.result = null;
    this.http.post<PredictResult>("/api/predict", this.flow).subscribe({
      next: (result) => {
        this.saved=false;
        this.result = result;
        this.busy = false;
        if (window.innerWidth < 850)
          requestAnimationFrame(() =>
            document
              .getElementById("prediction")
              ?.scrollIntoView({ block: "start" }),
          );
      },
      error: (response) => {
        this.error =
          response.error?.detail ||
          response.error?.error ||
          "Inference service unreachable.";
        this.busy = false;
      },
    });
  }

  probability(v: number): string {
    if (v > 0 && v < 0.0001) return "<0.01%";
    if (v < 1 && v > 0.9999) return ">99.99%";
    return percent(v);
  }
  edited(): void {
    this.result = null;
    this.notice = "";
    this.error = "";
  }
  get isBenign(): boolean {
    return (
      (this.result?.predicted_attack_type ?? "").toLowerCase() === "normal"
    );
  }
  get sortedProbabilities(): [string, number][] {
    return Object.entries(this.result?.class_probabilities ?? {}).sort(
      (a, b) => b[1] - a[1],
    );
  }

  get leaderboard(): { name: string; value: number; trainTime: number }[] {
    const rows = this.benchmark.multiclass;
    if (!rows.length) return [];
    const metric = this.leaderboardMetric;
    return rows
      .map((r) => ({
        name: r["Model"] ?? "",
        value: parseFloat(r[metric] ?? "0") || 0,
        trainTime: parseFloat(r["Train Time (s)"] ?? "0") || 0,
      }))
      .sort((a, b) => b.value - a.value)
      .slice(0, 8);
  }

  fmtPct(v: number): string {
    return percent(v);
  }

  get taxonomy(): string[] {
    return this.classNames.length ? this.classNames : FALLBACK_CLASSES;
  }
}
