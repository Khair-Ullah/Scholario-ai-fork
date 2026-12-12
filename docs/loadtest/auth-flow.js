import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: Number(__ENV.VUS || 20),
  duration: __ENV.DURATION || "2m",
  thresholds: {
    http_req_failed: ["rate<0.02"],
    http_req_duration: ["p(95)<1500"],
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8000";

export function setup() {
  // 1) get CSRF cookie/token
  const csrfRes = http.get(`${BASE}/api/auth/csrf`);
  check(csrfRes, { "csrf 200": (r) => r.status === 200 });
  const csrf = csrfRes.json("token");

  // 2) login ONCE (do not login inside default() or you'll hit 5/min rate limit)
  const login = http.post(
    `${BASE}/api/auth/login`,
    JSON.stringify({ email: __ENV.EMAIL, password: __ENV.PASSWORD }),
    { headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf } }
  );
  check(login, { "login 200": (r) => r.status === 200 });

  const jar = http.cookieJar();
  const cookies = jar.cookiesForURL(BASE);
  const access = cookies.access_token && cookies.access_token[0];
  if (!access) throw new Error("No access_token cookie. Check credentials / email verification / APP_ENV.");

  return { access, csrf };
}

export default function (data) {
  const authHeaders = {
    Cookie: `access_token=${data.access}; csrftoken=${data.csrf}`,
    "X-CSRF-Token": data.csrf,
  };

  const me = http.get(`${BASE}/api/auth/me`, { headers: authHeaders });
  check(me, { "me 200": (r) => r.status === 200 });

  const browse = http.get(`${BASE}/api/scholarships?page=1&page_size=20&sort=best_chance`, { headers: authHeaders });
  check(browse, { "browse 200": (r) => r.status === 200 });

  const matchPayload = JSON.stringify({
    page: 1,
    page_size: 20,
    sort: "best_chance",
    profile: {
      target_level: "Master",
      ielts_status: "taking_7",
      gpa_scale: "4.0",
      gpa_value: 3.2,
      host_countries: [],
      fields_of_study: [],
    },
  });
  const match = http.post(`${BASE}/api/scholarships/match`, matchPayload, {
    headers: { ...authHeaders, "Content-Type": "application/json" },
  });
  check(match, { "match 200": (r) => r.status === 200 });

  sleep(1);
}
