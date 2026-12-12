import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: Number(__ENV.VUS || 10),
  duration: __ENV.DURATION || "1m",
  thresholds: {
    http_req_failed: ["rate<0.02"],
    http_req_duration: ["p(95)<2000"],
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8000";

export function setup() {
  const csrfRes = http.get(`${BASE}/api/auth/csrf`);
  check(csrfRes, { "csrf 200": (r) => r.status === 200 });
  const csrf = csrfRes.json("token");

  const login = http.post(
    `${BASE}/api/auth/login`,
    JSON.stringify({ email: __ENV.EMAIL, password: __ENV.PASSWORD }),
    { headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf } }
  );
  check(login, { "login 200": (r) => r.status === 200 });

  const jar = http.cookieJar();
  const cookies = jar.cookiesForURL(BASE);
  const access = cookies.access_token && cookies.access_token[0];
  if (!access) throw new Error("No access_token cookie. Check credentials / verification / APP_ENV.");

  return { access, csrf };
}

export default function (data) {
  const headers = {
    Cookie: `access_token=${data.access}; csrftoken=${data.csrf}`,
    "X-CSRF-Token": data.csrf,
    "Content-Type": "application/json",
  };

  const payload = JSON.stringify({
    message: "What IELTS score is usually needed for scholarships in Canada?",
  });
  const res = http.post(`${BASE}/api/ai/chat`, payload, { headers });
  check(res, {
    "chat 200": (r) => r.status === 200,
    "chat has message": (r) => {
      try { return Boolean(r.json("message.content")); } catch (e) { return false; }
    },
  });

  sleep(1);
}
