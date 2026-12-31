import { useEffect, useState } from "react";
import { Monitor, Moon, Sun } from "lucide-react";

const modes = ["system", "light", "dark"] as const;
const icons = { system: Monitor, light: Sun, dark: Moon };
type Mode = (typeof modes)[number];

const read = (): Mode => {
  try { return modes.find((m) => m === localStorage.getItem("theme")) ?? "system"; } catch { return "system"; }
};

export function ThemeToggle() {
  const [mode, setMode] = useState<Mode>(read);
  useEffect(() => {
    const media = matchMedia("(prefers-color-scheme: dark)");
    const apply = () => document.documentElement.classList.toggle("dark", mode === "dark" || (mode === "system" && media.matches));
    apply();
    try { localStorage.setItem("theme", mode); } catch { /* storage unavailable */ }
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [mode]);
  const Icon = icons[mode];
  return (
    <button className="btn-plain" aria-label={`Theme: ${mode}. Change theme`} onClick={() => setMode(modes[(modes.indexOf(mode) + 1) % 3])}>
      <Icon size={18} />
    </button>
  );
}
