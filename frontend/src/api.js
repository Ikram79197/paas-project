// Client HTTP de l'API : ajoute le token JWT et transforme les erreurs en messages lisibles.

const BASE = "/api";
const TOKEN_KEY = "paas_token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function readError(status, body) {
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    // Erreur de validation FastAPI (422) : on garde le premier message
    const d = detail[0];
    const field = d.loc?.[d.loc.length - 1];
    return field ? `${field} : ${d.msg}` : d.msg;
  }
  return `Erreur ${status}`;
}

async function request(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let payload;
  if (form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    payload = new URLSearchParams(form);
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  const res = await fetch(BASE + path, { method, headers, body: payload });
  if (res.status === 401 && token) {
    tokenStore.clear();
    window.dispatchEvent(new Event("paas:logout"));
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, readError(res.status, data));
  return data;
}

export const api = {
  register: (email, password) => request("/auth/register", { method: "POST", body: { email, password } }),
  login: (email, password) => request("/auth/login", { method: "POST", form: { username: email, password } }),
  me: () => request("/auth/me"),

  listApps: () => request("/apps"),
  getApp: (name) => request(`/apps/${name}`),
  createApp: (data) => request("/apps", { method: "POST", body: data }),
  updateApp: (name, data) => request(`/apps/${name}`, { method: "PATCH", body: data }),
  deleteApp: (name) => request(`/apps/${name}`, { method: "DELETE" }),

  deploy: (name) => request(`/apps/${name}/deploy`, { method: "POST" }),
  action: (name, action) => request(`/apps/${name}/${action}`, { method: "POST" }),
  scale: (name, instances) => request(`/apps/${name}/scale`, { method: "POST", body: { instances } }),

  addDatabase: (name, engine) => request(`/apps/${name}/database`, { method: "POST", body: { engine } }),
  suggestDatabase: (name) => request(`/apps/${name}/database/suggest`),
  deleteDatabase: (name) => request(`/apps/${name}/database`, { method: "DELETE" }),

  deployments: (name) => request(`/apps/${name}/deployments`),
  logs: (name, tail = 100) => request(`/apps/${name}/logs?tail=${tail}`),
  stats: (name) => request(`/apps/${name}/stats`),
};
