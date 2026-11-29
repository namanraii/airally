import { apiGet, apiPost, readChat } from "./client";

test("maps an error envelope", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify({ error: { message: "Check the highlighted fields." } }), { status: 422 })),
  );
  await expect(apiGet("/api/v1/air")).rejects.toThrow("Check the highlighted fields.");
});

test("posts json and reads a chat stream", async () => {
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify({ ok: true }), { status: 200 })),
  );
  await apiPost("/api/v1/simulate/indoor", { cadr_m3h: 10 });
  const stream = new Response('data: {"type":"token","text":"Hello"}\n\n');
  const text = await readChat(stream, (value) => calls.push(value));
  expect(text).toBe("Hello");
  expect(calls).toEqual(["Hello"]);
});
