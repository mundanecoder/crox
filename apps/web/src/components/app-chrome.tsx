"use client";

import { useState } from "react";

import Navbar from "@/components/sections/navbar/default";
import { ThemeCustomizer } from "@/components/ui/theme-customizer";

export function AppChrome() {
  const [isThemeOpen, setIsThemeOpen] = useState(false);

  return (
    <>
      <Navbar onChangeTheme={() => setIsThemeOpen(true)} />
      <ThemeCustomizer
        isOpen={isThemeOpen}
        onClose={() => setIsThemeOpen(false)}
      />
    </>
  );
}
