const analysisUrl = process.env.ANALYSIS_SERVICE_URL ?? "http://127.0.0.1:8000";

export async function GET() {
  try {
    const response = await fetch(`${analysisUrl}/api/demo`, { cache: "no-store" });
    return new Response(response.body, { status: response.status, headers: { "content-type": "application/json" } });
  } catch {
    return Response.json({ error: "Analysis service is unavailable. Start it with `uv run cascade serve --host 127.0.0.1 --port 8000`." }, { status: 503 });
  }
}
