
const BACKEND_URL = process.env.API_INTERNAL_URL;

async function proxyRequest(request, context) {
  if (!BACKEND_URL) {
    return Response.json(
      { detail: "API_INTERNAL_URL is not configured" },
      { status: 500 }
    );
  }

  const { path } = await context.params;
  const target = new URL(
    path.map(encodeURIComponent).join("/"),
    BACKEND_URL.endsWith("/") ? BACKEND_URL : `${BACKEND_URL}/`
  );

  target.search = new URL(request.url).search;

  const headers = new Headers();
  const contentType = request.headers.get("content-type");

  if (contentType) headers.set("content-type", contentType);
  headers.set("accept", "application/json");

  const method = request.method;
  const body = ["GET", "HEAD"].includes(method)
    ? undefined
    : await request.arrayBuffer();

  try {
    const response = await fetch(target, {
      method,
      headers,
      body,
      cache: "no-store",
    });

    return new Response(response.body, {
      status: response.status,
      headers: {
        "content-type":
          response.headers.get("content-type") || "application/json",
      },
    });
  } catch {
    return Response.json(
      { detail: "Cannot connect to SSL inventory backend" },
      { status: 502 }
    );
  }
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest;
export const DELETE = proxyRequest;
