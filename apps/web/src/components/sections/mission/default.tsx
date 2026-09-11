import { Section } from "../../ui/section";

export default function Mission() {
  return (
    <Section id="mission">
      <div className="mx-auto grid max-w-container gap-10 lg:grid-cols-[0.9fr_1.1fr] lg:items-center">
        <div>
          <p className="text-sm font-semibold text-brand">Mission</p>
          <h2 className="mt-4 text-3xl font-semibold leading-tight sm:text-5xl">
            A place where public pain becomes public record.
          </h2>
          <p className="mt-5 max-w-xl text-base font-medium leading-7 text-muted-foreground">
            Croxz is not about one political party. It is about systems,
            responsibility, evidence, and people working together until an issue
            gets a visible path forward.
          </p>
          <p className="mt-4 max-w-xl text-base font-medium leading-7 text-muted-foreground">
            Lawyers, experts, activists, journalists, and people harmed by the
            system should be able to join the same issue room, understand what
            failed, and push for change with facts. The goal is to change the
            system, not destroy it.
          </p>
        </div>
        <div className="relative overflow-hidden rounded-2xl bg-card shadow-2xl ring-1 ring-border/35 dark:ring-white/10">
          <iframe
            className="aspect-video w-full"
            src="https://www.youtube.com/embed/UqdLf3Ghr30"
            title="Croxz mission video"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
            allowFullScreen
          />
        </div>
      </div>
    </Section>
  );
}
