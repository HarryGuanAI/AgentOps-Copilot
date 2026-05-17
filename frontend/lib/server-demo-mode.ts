import { cookies } from "next/headers";

import { demoModeCookieName } from "@/lib/demo-mode";

export function isDemoModeEnabled() {
  return cookies().get(demoModeCookieName)?.value === "on";
}
