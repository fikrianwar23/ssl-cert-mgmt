
const BACKEND_URL = process.env.API_INTERNAL_URL;

async function proxyRequest(request, context) {
  if (!BACKEND_URL) {
    return Response.json(
      { detail: "API_INTERNAL_URL is not configured" },
      { status: 500 }
    );
  }

  try {
    const { path } = await context.params;

    const base = BACKEND_URL.endsWith("/")
      ? BACKEND_URL
      : `${BACKEND_URL}/`;

    const target = new URL(
      path.map(encodeURIComponent).join("/"),
      base
    );

    target.search = new URL(request.url).search;

    const headers = new Headers();
    const contentType = request.headers.get("content-type");

    if (contentType) headers.set("content-type", contentType);
    headers.set("accept", request.headers.get("accept") || "application/json");

    const method = request.method;
    const body = ["GET", "HEAD"].includes(method)
      ? undefined
      : await request.arrayBuffer();

    const response = await fetch(target, {
      method,
      headers,
      body,
      cache: "no-store",
    });

    const responseHeaders = new Headers();
    const responseContentType = response.headers.get("content-type");

    if (responseContentType) {
      responseHeaders.set("content-type", responseContentType);
    }

    return new Response(response.body, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch (error) {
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
export const OPTIONS = proxyRequest;
