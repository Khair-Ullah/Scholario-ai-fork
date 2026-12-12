import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "30s", target: 10 },  // warm up
    { duration: "1m", target: 30 },   // normal load
    { duration: "1m", target: 60 },   // push
    { duration: "30s", target: 0 },   // cool down
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],      // <1% errors
    http_req_duration: ["p(95)<1200"],   // 95% under 1.2s
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8000";

export default function () {
  const res = http.batch([
    ["GET", `${BASE}/health`],
    ["GET", `${BASE}/api/public/stats`],
    ["GET", `${BASE}/api/scholarships?page=1&page_size=20&sort=best_chance`],
  ]);

  check(res[0], { "health 200": (r) => r.status === 200 });
  check(res[1], { "stats 200": (r) => r.status === 200, "stats has scholarships": (r) => r.json("scholarships") > 0 });
  check(res[2], { "browse 200": (r) => r.status === 200 });

  sleep(1);
}
