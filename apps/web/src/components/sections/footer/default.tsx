import { CroxzWordmark } from "@/components/app/crox-logo-mark";

export default function Footer() {
  return (
    <footer className="px-4 py-8">
      <div className="mx-auto flex max-w-container flex-col gap-4 text-sm font-medium text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
        <p>
          <CroxzWordmark className="inline" />{" "}
          is an issue-based civic action network.
        </p>
        <p>Public issues. Public evidence. Public accountability.</p>
      </div>
    </footer>
  );
}
