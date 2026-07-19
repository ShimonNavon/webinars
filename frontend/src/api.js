function getCookie(name) {
  const m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return m ? decodeURIComponent(m[2]) : null;
}

export class ApiError extends Error {
  constructor(status, data) {
    super(typeof data?.detail === "string" ? data.detail : "שגיאה בבקשה");
    this.status = status;
    this.data = data;
  }
}

async function request(method, url, body) {
  const opts = { method, credentials: "same-origin", headers: {} };
  if (body !== undefined) {
    if (body instanceof FormData) {
      opts.body = body;
    } else {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
  }
  if (method !== "GET") {
    opts.headers["X-CSRFToken"] = getCookie("csrftoken") || "";
  }
  const res = await fetch(url, opts);
  if (res.status === 204) return null;
  let data = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON response */
  }
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

export const api = {
  get: (url) => request("GET", url),
  post: (url, body) => request("POST", url, body),
  patch: (url, body) => request("PATCH", url, body),
};

export function firstError(err) {
  if (!(err instanceof ApiError) || !err.data) return err.message || "משהו השתבש. נסו שוב.";
  if (typeof err.data.detail === "string") return err.data.detail;
  const key = Object.keys(err.data)[0];
  const val = err.data[key];
  return Array.isArray(val) ? val[0] : String(val);
}

export function fmtDate(iso) {
  return new Intl.DateTimeFormat("he-IL", {
    weekday: "long", day: "numeric", month: "long",
  }).format(new Date(iso));
}

export function fmtTime(iso) {
  return new Intl.DateTimeFormat("he-IL", { hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
}

export function fmtPrice(price) {
  const n = Number(price);
  return n === 0 ? "ללא עלות" : `₪${n.toLocaleString("he-IL")}`;
}
