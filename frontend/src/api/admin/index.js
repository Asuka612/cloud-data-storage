import { useMemo } from "react";
import { useApiFetch } from "../../authContext";
import { createRequest } from "../client";
import { createBillingApi } from "./billing";
import { createMonitoringApi } from "./monitoring";
import { createPlansApi } from "./plans";
import { createUsersApi } from "./users";

// Gom API quản trị theo đúng 4 router con của backend: users, plans, billing, monitoring
export function useAdminApi() {
  const apiFetch = useApiFetch();

  return useMemo(() => {
    const request = createRequest(apiFetch);

    return {
      users: createUsersApi(request),
      plans: createPlansApi(request),
      billing: createBillingApi(request),
      monitoring: createMonitoringApi(request),
    };
  }, [apiFetch]);
}
