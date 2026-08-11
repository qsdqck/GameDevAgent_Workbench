import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("检查后端期间显示加载状态，成功后显示在线状态", async () => {
  let resolveHealth: ((response: Response) => void) | undefined;
  const healthResponse = new Promise<Response>((resolve) => {
    resolveHealth = resolve;
  });
  vi.stubGlobal("fetch", vi.fn(() => healthResponse));

  render(<App />);

  expect(screen.getByRole("status")).toHaveTextContent("正在检查");

  resolveHealth?.(
    new Response(JSON.stringify({ status: "ok" }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    }),
  );

  expect(await screen.findByText("后端在线")).toBeInTheDocument();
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
