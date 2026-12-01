import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      <p className="font-mono text-sm font-semibold text-violet-500">404</p>
      <h1 className="text-2xl font-bold tracking-tight">Page not found</h1>
      <p className="max-w-md text-sm text-zinc-500 dark:text-zinc-400">
        The workspace route you requested does not exist or has moved.
      </p>
      <Link href="/">
        <Button variant="outline">
          <ArrowLeft className="h-4 w-4" />
          Return home
        </Button>
      </Link>
    </div>
  );
}
