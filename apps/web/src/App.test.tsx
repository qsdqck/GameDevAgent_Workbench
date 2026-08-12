import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("检查本地环境期间显示加载状态，成功后显示三项服务状态", async () => {
  let resolveHealth: ((response: Response) => void) | undefined;
  const healthResponse = new Promise<Response>((resolve) => {
    resolveHealth = resolve;
  });
  vi.stubGlobal("fetch", vi.fn(() => healthResponse));

  render(<App />);

  expect(screen.getByRole("status")).toHaveTextContent("正在检查");

  resolveHealth?.(
    new Response(
      JSON.stringify({
        status: "ok",
        services: {
          api: { status: "ok", latency_ms: 0 },
          postgresql: { status: "ok", latency_ms: 12 },
          redis: { status: "ok", latency_ms: 4 },
        },
      }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      },
    ),
  );

  expect(await screen.findByText("本地环境运行正常")).toBeInTheDocument();
  expect(screen.getByText("接口服务")).toBeInTheDocument();
  expect(screen.getByText("PostgreSQL 数据库")).toBeInTheDocument();
  expect(screen.getByText("Redis 缓存")).toBeInTheDocument();
  expect(screen.getByText("12 毫秒")).toBeInTheDocument();
  expect(fetch).toHaveBeenCalledWith("/health", expect.any(Object));
});

test("无法连接后端时显示离线状态", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockRejectedValue(new TypeError("Failed to fetch")),
  );

  render(<App />);

  expect(await screen.findByText("后端离线")).toBeInTheDocument();
});

test("后端返回非成功状态时显示离线状态", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(null, { status: 503 })),
  );

  render(<App />);

  expect(await screen.findByText("后端离线")).toBeInTheDocument();
});

test("基础设施部分异常时显示服务受限和具体故障", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "degraded",
          services: {
            api: { status: "ok", latency_ms: 0 },
            postgresql: { status: "ok", latency_ms: 10 },
            redis: { status: "error", latency_ms: 2000 },
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    ),
  );

  render(<App />);

  expect(await screen.findByText("部分服务需要处理")).toBeInTheDocument();
  const postgresqlCard = screen.getByRole("article", {
    name: "PostgreSQL 数据库状态",
  });
  const redisCard = screen.getByRole("article", { name: "Redis 缓存状态" });
  expect(within(postgresqlCard).getByText("验证数据库连接")).toBeInTheDocument();
  expect(within(redisCard).getByText("验证缓存连接")).toBeInTheDocument();
  expect(within(redisCard).getByText("连接异常")).toBeInTheDocument();
});
