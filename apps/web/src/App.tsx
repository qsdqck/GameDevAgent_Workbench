import { useEffect, useState } from "react";

type HealthState = "checking" | "online" | "offline";

const healthLabels: Record<HealthState, string> = {
  checking: "正在检查",
  online: "后端在线",
  offline: "后端离线",
};

const healthDetails: Record<HealthState, string> = {
  checking: "正在连接 FastAPI 服务",
  online: "FastAPI 健康检查响应正常",
  offline: "无法连接 FastAPI 服务，请确认后端已经启动",
};

function isHealthy(payload: unknown): payload is { status: "ok" } {
  return (
    typeof payload === "object" &&
    payload !== null &&
    "status" in payload &&
    payload.status === "ok"
  );
}

export function App() {
  const [healthState, setHealthState] = useState<HealthState>("checking");

  useEffect(() => {
    const controller = new AbortController();

    void fetch("/health", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) {
          setHealthState("offline");
          return;
        }

        const payload: unknown = await response.json();
        setHealthState(isHealthy(payload) ? "online" : "offline");
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }

        setHealthState("offline");
      });

    return () => controller.abort();
  }, []);

  return (
    <main className="app-shell">
      <header className="hero">
        <p className="eyebrow">M1.3 · SERVICE STATUS</p>
        <h1>GameDev Agent Workbench</h1>
        <p className="subtitle">面向 Godot 4.x 2D 研发流程的智能体工作台</p>
      </header>

      <section
        className={`health-card health-card--${healthState}`}
        role="status"
        aria-live="polite"
      >
        <div className="health-heading">
          <span className="health-dot" aria-hidden="true" />
          <div>
            <p className="health-caption">后端服务</p>
            <h2>{healthLabels[healthState]}</h2>
          </div>
        </div>
        <p className="health-detail">{healthDetails[healthState]}</p>
      </section>

      <footer className="scope-note">
        <span>Godot 4.x · 2D · GDScript</span>
        <span>当前仅验证前后端连通性</span>
      </footer>
    </main>
  );
}
