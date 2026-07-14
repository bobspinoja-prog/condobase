import { Database } from "lucide-react";
import { Card } from "./card";

export function EmptyState({ title, message }: { title: string; message: string }) {
  return (
    <Card className="flex min-h-52 flex-col items-center justify-center px-6 py-12 text-center">
      <Database className="mb-3 h-8 w-8 text-subtle" />
      <h3 className="text-base font-semibold text-text">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-muted">{message}</p>
    </Card>
  );
}
