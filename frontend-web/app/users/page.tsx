"use client";

import { AuthGuard } from "@/components/layout/auth-guard";
import { UsersClient } from "@/components/users/users-client";

export default function UsersPage() {
  return (
    <AuthGuard permissions={["users.manage"]}>
      <UsersClient />
    </AuthGuard>
  );
}
