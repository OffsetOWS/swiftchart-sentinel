import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "@fontsource-variable/syne";
import { Moon, Sun } from "lucide-react";
import SentinelScreen from "./components/SentinelScreen.jsx";
import "./styles/tokens.css";
import "./styles/global.css";

function App() {
  const [light, setLight] = useState(false);

  return (
    <div className={light ? "sentinel-standalone light" : "sentinel-standalone"} data-theme={light ? "light" : "dark"}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", maxWidth: 680, margin: "0 auto", padding: "16px 20px 0" }}>
        <strong style={{ fontFamily: "var(--font-display, Syne, sans-serif)", letterSpacing: "-0.02em" }}>swiftchart · sentinel</strong>
        <button
          type="button"
          onClick={() => setLight((value) => !value)}
          aria-label="Toggle theme"
          style={{ background: "transparent", border: "1px solid var(--border-subtle, #2a2a2a)", borderRadius: 999, padding: "6px 10px", color: "inherit", cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 6 }}
        >
          {light ? <Moon size={15} /> : <Sun size={15} />}
          <span style={{ fontSize: 12 }}>{light ? "Dark" : "Light"}</span>
        </button>
      </header>
      <main style={{ maxWidth: 680, margin: "0 auto", padding: "8px 20px 48px" }}>
        <SentinelScreen light={light} />
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>
);
