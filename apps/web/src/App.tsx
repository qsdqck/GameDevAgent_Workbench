import { useEffect, useState } from "react";

type ServiceKey = "api" | "postgresql" | "redis";
type ServiceState = "ok" | "error";

type ServiceHealth = {
  status: ServiceState;
  latency_ms: number;
};

type HealthPayload = {
  status: "ok" | "degraded";
  services: Record<ServiceKey, ServiceHealth>;
};

type PageState =
  | { kind: "checking" }
  | { kind: "ready"; health: HealthPayload }
  | { kind: "offline" };

type ServiceDisplay = ServiceHealth & {
  key: ServiceKey;
  name: string;
  description: string;
  mark: string;
};

type ServiceMetadata = Pick<
  ServiceDisplay,
  "key" | "name" | "description" | "mark"
>;

const serviceRegistry: readonly ServiceMetadata[] = [
  {
    key: "api",
    name: "接口服务",
    description: "验证接口服务连接",
    mark: "接",
  },
  {
    key: "postgresql",
    name: "PostgreSQL 数据库",
    description: "验证数据库连接",
    mark: "数",
  },
  {
    key: "redis",
    name: "Redis 缓存",
    description: "验证缓存连接",
    mark: "缓",
  },
] as const;

function isServiceHealth(value: unknown): value is ServiceHealth {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const candidate = value as Partial<ServiceHealth>;
  return (
    (candidate.status === "ok" || candidate.status === "error") &&
    typeof candidate.latency_ms === "number"
  );
}

function isHealthPayload(value: unknown): value is HealthPayload {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const candidate = value as Partial<HealthPayload>;
  if (
    (candidate.status !== "ok" && candidate.status !== "degraded") ||
    typeof candidate.services !== "object" ||
    candidate.services === null
  ) {
    return false;
  }

  return serviceRegistry.every(({ key }) =>
    isServiceHealth(candidate.services?.[key]),
  );
}

function servicesFor(health: HealthPayload): ServiceDisplay[] {
  return serviceRegistry.map((metadata) => ({
    ...metadata,
    ...health.services[metadata.key],
  }));
}

export function App() {
  const [pageState, setPageState] = useState<PageState>({ kind: "checking" });

  useEffect(() => {
    const controller = new AbortController();

    void fetch("/health", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) {
          setPageState({ kind: "offline" });
          return;
        }

        const payload: unknown = await response.json();
        setPageState(
          isHealthPayload(payload)
            ? { kind: "ready", health: payload }
            : { kind: "offline" },
        );
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }

        setPageState({ kind: "offline" });
      });

    return () => controller.abort();
  }, []);

  const overall =
    pageState.kind === "checking"
      ? {
          tone: "checking",
          label: "正在检查",
          title: "正在检查本地服务",
          detail: "正在连接接口、数据库与缓存，请稍候。",
        }
      : pageState.kind === "offline"
        ? {
            tone: "offline",
            label: "连接失败",
            title: "后端离线",
            detail: "请先启动 FastAPI 服务，再刷新此页面。",
          }
        : {
            tone: pageState.health.status === "ok" ? "online" : "degraded",
            label: pageState.health.status === "ok" ? "运行正常" : "服务受限",
            title:
              pageState.health.status === "ok"
                ? "本地环境运行正常"
                : "部分服务需要处理",
            detail:
              pageState.health.status === "ok"
                ? "三项基础服务均已连接，可以继续开发。"
                : "部分基础服务连接异常，请查看下方明细。",
          };

  const services = pageState.kind === "ready" ? servicesFor(pageState.health) : [];

  return (
    <main className="app-shell">
      <nav className="topbar" aria-label="产品信息">
        <div className="brand-mark" aria-hidden="true">
          游
        </div>
        <div className="brand-copy">
          <strong>游戏研发智能体工作台</strong>
          <span>本地开发环境</span>
        </div>
        <span className="milestone">里程碑一 · 第四步</span>
      </nav>

      <header className="hero">
        <p className="eyebrow">本地研发环境</p>
        <h1>让游戏开发环境，<br />始终清晰可见。</h1>
        <p className="subtitle">
          面向 Godot 二维游戏研发流程，集中查看接口、数据库与缓存服务的实时连接状态。
        </p>
      </header>

      <section
        className={`summary-card summary-card--${overall.tone}`}
        role="status"
        aria-live="polite"
      >
        <div className="summary-signal" aria-hidden="true">
          <span />
        </div>
        <div className="summary-copy">
          <span className="summary-label">{overall.label}</span>
          <h2>{overall.title}</h2>
          <p>{overall.detail}</p>
        </div>
        <div className="summary-meta">
          <span>检查范围</span>
          <strong>三项服务</strong>
        </div>
      </section>

      <section className="services-section" aria-labelledby="services-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">服务明细</p>
            <h2 id="services-title">本地基础设施</h2>
          </div>
          <span className="readonly-badge">只读健康检查</span>
        </div>

        <div className="service-grid">
          {pageState.kind === "ready"
            ? services.map((service) => (
                <article
                  className={`service-card service-card--${service.status}`}
                  key={service.key}
                  aria-label={`${service.name}状态`}
                >
                  <div className="service-card__top">
                    <span className="service-mark" aria-hidden="true">
                      {service.mark}
                    </span>
                    <span className="service-state">
                      <span aria-hidden="true" />
                      {service.status === "ok" ? "运行正常" : "连接异常"}
                    </span>
                  </div>
                  <h3>{service.name}</h3>
                  <p>{service.description}</p>
                  <div className="service-latency">
                    <span>响应耗时</span>
                    <strong>{service.latency_ms} 毫秒</strong>
                  </div>
                </article>
              ))
            : serviceRegistry.map((service) => (
                <article
                  className="service-card service-card--waiting"
                  key={service.key}
                  aria-label={`${service.name}状态`}
                >
                  <div className="service-card__top">
                    <span className="service-mark" aria-hidden="true">
                      {service.mark}
                    </span>
                    <span className="service-state">
                      <span aria-hidden="true" />
                      {pageState.kind === "checking" ? "等待检查" : "等待后端"}
                    </span>
                  </div>
                  <h3>{service.name}</h3>
                  <p>{service.description}</p>
                  <div className="service-latency">
                    <span>响应耗时</span>
                    <strong>—</strong>
                  </div>
                </article>
              ))}
        </div>
      </section>

      <footer className="scope-note">
        <span>Godot 4.x · 二维游戏 · GDScript</span>
        <span>本页面不会读取或修改业务数据</span>
      </footer>
    </main>
  );
}
