import { AppChrome } from "@/components/app-chrome";
import { AmbientIssueBackdrop } from "@/components/ambient-issue-backdrop";
import CTA from "@/components/sections/cta/default";
import FAQ from "@/components/sections/faq/default";
import Footer from "@/components/sections/footer/default";
import Hero from "@/components/sections/hero/default";
import Items from "@/components/sections/items/default";
import Mission from "@/components/sections/mission/default";
import Stats from "@/components/sections/stats/default";

export default function Home() {
  return (
    <main className="relative isolate min-h-screen w-full overflow-x-clip bg-background text-foreground">
      <AmbientIssueBackdrop />
      <AppChrome />
      <div className="relative z-10">
        <Hero />
        <Mission />
        <Items />
        <Stats />
        <FAQ />
        <CTA />
        <Footer />
      </div>
    </main>
  );
}
