const DEFAULT_API_URL = "http://127.0.0.1:8000/api/v1";

export class ApiError extends Error {
  constructor(message, status, details, code) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
    this.code = code;
  }
}

export function getApiBaseUrl() {
  return (import.meta.env.VITE_API_URL || DEFAULT_API_URL).replace(/\/$/, "");
}

export function buildApiUrl(path, params) {
  const apiBaseUrl = getApiBaseUrl();
  let normalizedPath = path;

  if (/^https?:\/\//i.test(path)) {
    normalizedPath = path;
  } else {
    const apiBase = new URL(apiBaseUrl);
    const basePath = apiBase.pathname.replace(/\/$/, "");
    if (path.startsWith(basePath + "/")) {
      normalizedPath = path.slice(basePath.length);
    }
    if (!normalizedPath.startsWith("/")) {
      normalizedPath = `/${normalizedPath}`;
    }
  }

  const url = /^https?:\/\//i.test(normalizedPath)
    ? new URL(normalizedPath)
    : new URL(`${apiBaseUrl}${normalizedPath}`);
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value === undefined || value === null || value === "") {
        return;
      }
      url.searchParams.set(key, String(value));
    });
  }
  return url.toString();
}

export async function apiRequest(path, options = {}) {
  const { params, headers, body, ...rest } = options;

  // Inject auth token if available
  const authToken = localStorage.getItem("s2a-bio-access-token");
  const mergedHeaders = {
    Accept: "application/json",
    ...headers,
  };
  if (authToken && !mergedHeaders.Authorization) {
    mergedHeaders.Authorization = `Bearer ${authToken}`;
  }

  const response = await fetch(buildApiUrl(path, params), {
    ...rest,
    headers: mergedHeaders,
    body,
  });

  // Handle 401 — attempt token refresh (skip for auth endpoints to avoid loops)
  if (response.status === 401 && !path.startsWith("/auth/")) {
    const refreshToken = localStorage.getItem("s2a-bio-refresh-token");
    if (refreshToken) {
      try {
        const refreshResp = await fetch(buildApiUrl("/auth/refresh"), {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (refreshResp.ok) {
          const data = await refreshResp.json();
          localStorage.setItem("s2a-bio-access-token", data.access_token);
          localStorage.setItem("s2a-bio-refresh-token", data.refresh_token);
          localStorage.setItem("s2a-bio-user", JSON.stringify(data.user));
          // Retry original request with new token
          mergedHeaders.Authorization = `Bearer ${data.access_token}`;
          const retryResponse = await fetch(buildApiUrl(path, params), {
            ...rest,
            headers: mergedHeaders,
            body,
          });
          if (!retryResponse.ok) {
            const retryPayload = await retryResponse.json().catch(() => null);
            const retryError = retryPayload?.error;
            throw new ApiError(
              retryError?.message || `Request failed with status ${retryResponse.status}.`,
              retryResponse.status,
              retryError?.details || null,
              retryError?.code || "request_failed",
            );
          }
          const ct = retryResponse.headers.get("content-type") || "";
          return ct.includes("application/json") ? retryResponse.json() : retryResponse;
        }
      } catch (err) {
        if (err instanceof ApiError) throw err;
        // Refresh failed — fall through to clear auth
      }
      // Refresh failed — clear tokens and redirect to login
      localStorage.removeItem("s2a-bio-access-token");
      localStorage.removeItem("s2a-bio-refresh-token");
      localStorage.removeItem("s2a-bio-user");
      window.location.href = "/login";
      return;
    }
  }

  if (!response.ok) {
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const error = payload?.error;
    throw new ApiError(
      error?.message || `Request failed with status ${response.status}.`,
      response.status,
      error?.details || null,
      error?.code || "request_failed",
    );
  }
  const contentType = response.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) {
    return response;
  }
  return response.json();
}
