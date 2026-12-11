const analysisUrl = process.env.ANALYSIS_SERVICE_URL ?? "http://127.0.0.1:8000";

export async function POST(request: Request) {
  try {
    const form = await request.formData();
    const response = await fetch(`${analysisUrl}/api/analyze`, { method: "POST", body: form, cache: "no-store" });
    return new Response(response.body, { status: response.status, headers: { "content-type": "application/json" } });
  } catch {
    return Response.json({ error: "Analysis service is unavailable." }, { status: 503 });
  }
}
