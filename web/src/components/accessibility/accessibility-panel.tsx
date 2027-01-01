import * as React from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Sun, Moon, Eye, RotateCcw, Plus, Minus, Info } from "lucide-react";
import { cn } from "@/lib/utils";

type Theme = "light" | "dark" | "high-contrast";
type TextSize = 100 | 125 | 150 | 200;
type Lang = "en" | "sw";

interface AccessibilityState {
  theme: Theme;
  textSize: TextSize;
  dyslexiaFont: boolean;
  lineSpacing: number;
  letterSpacing: number;
  reduceMotion: boolean;
  highlightLinks: boolean;
  focusRing: boolean;
  readAloud: boolean;
  plainLanguage: boolean;
  lang: Lang;
}

const DEFAULT_STATE: AccessibilityState = {
  theme: "light",
  textSize: 100,
  dyslexiaFont: false,
  lineSpacing: 1.5,
  letterSpacing: 0,
  reduceMotion: false,
  highlightLinks: false,
  focusRing: false,
  readAloud: false,
  plainLanguage: false,
  lang: "en",
};

const STORAGE_KEY = "acc-a11y-settings";

function loadState(): AccessibilityState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<AccessibilityState>;
      return { ...DEFAULT_STATE, ...parsed };
    }
  } catch {
    // localStorage unavailable — use defaults
  }
  return DEFAULT_STATE;
}

function saveState(state: AccessibilityState) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore
  }
}

const SWAHILI_LABELS: Record<string, string> = {
  "Text size": "Ukubwa wa herufi",
  "High contrast": "Mwoto wa juu",
  "Dark mode": "Mwelekeo wa jioni",
  "Dyslexia-friendly font": "Fonti ya kusoma rahisi",
  "Line spacing": "Ukumbusho wa mstari",
  "Letter spacing": "Ukumbusho wa herufi",
  "Reduce motion": "Punguza mchakato",
  "Highlight links": "Angalia mwunganiko",
  "Focus ring": "Ringi ya kutia msingi",
  "Read aloud": "Soma sauti",
  "Plain language": "Lugha rahisi",
  "Language": "Lugha",
  "English": "Kiingereza",
  "Kiswahili": "Kiswahili",
  "Reset all": "Vifumbo vya mazingira",
  "Close": "Funga",
  "Accessibility": "Uwezekano wa kutumia",
};

function t(key: string, state: AccessibilityState): string {
  if (state.lang === "sw") return SWAHILI_LABELS[key] ?? key;
  return key;
}

export function AccessibilityPanel() {
  const [state, setState] = React.useState<AccessibilityState>(DEFAULT_STATE);
  const [open, setOpen] = React.useState(false);
  const [speaking, setSpeaking] = React.useState(false);
  const utteranceRef = React.useRef<SpeechSynthesisUtterance | null>(null);

  React.useEffect(() => {
    const saved = loadState();
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const prefersHighContrast = window.matchMedia("(prefers-contrast: more)").matches;
    const prefersReduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    setState((prev) => ({
      ...saved,
      theme: saved.theme === "light" && prefersDark ? "dark" : saved.theme,
      reduceMotion: saved.reduceMotion || prefersReduceMotion,
    }));
    if (prefersHighContrast) {
      setState((prev) => ({ ...prev, theme: "high-contrast" }));
    }
  }, []);

  React.useEffect(() => {
    const root = document.documentElement;
    root.classList.remove("theme-light", "theme-dark", "theme-high-contrast");
    root.classList.add(`theme-${state.theme}`);
    root.style.fontSize = `${(state.textSize / 100) * 100}%`;
    if (state.dyslexiaFont) {
      root.style.fontFamily = "'Atkinson Hyperlegible', var(--font-sans)";
    } else {
      root.style.fontFamily = "var(--font-sans)";
    }
    root.style.lineHeight = String(state.lineSpacing);
    root.style.letterSpacing = `${state.letterSpacing}px`;
  }, [state]);

  const speak = React.useCallback((text: string) => {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = state.lang === "sw" ? "sw-KE" : "en-KE";
      utteranceRef.current = u;
      u.onend = () => setSpeaking(false);
      u.onerror = () => setSpeaking(false);
      window.speechSynthesis.speak(u);
      setSpeaking(true);
    }
  }, [state.lang]);

  const stop = React.useCallback(() => {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeaking(false);
  }, []);

  const toggleReadAloud = React.useCallback(() => {
    if (speaking) {
      stop();
    } else if (state.readAloud) {
      const selection = window.getSelection()?.toString() || "";
      if (selection) {
        speak(selection);
      }
    }
  }, [speaking, state.readAloud, speak, stop]);

  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger asChild>
        <button
          type="button"
          className="fixed z-[75] bottom-4 right-4 flex items-center gap-2 rounded-full bg-navy-900 text-white px-4 py-2.5 text-sm font-medium shadow-lg focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2"
          aria-haspopup="dialog"
          data-testid="accessibility-button"
        >
          <Info size={18} />
          <span className="hidden sm:inline">{t("Accessibility", state)}</span>
        </button>
      </Dialog.Trigger>
      <Dialog.Content className="w-80 p-4 max-h-[85vh] overflow-y-auto" role="dialog" aria-modal="true" aria-labelledby="a11y-panel-title">
        <div className="space-y-4 pt-2">
          <h3 id="a11y-panel-title" className="text-sm font-semibold">{t("Accessibility", state)}</h3>
          <p className="text-xs text-slate-500">Customise how this portal looks and works for you.</p>

          <section className="space-y-2">
            <label className="text-xs font-semibold">{t("Theme", state)}</label>
            <div className="flex gap-2">
              {(["light", "dark", "high-contrast"] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  role="radio"
                  aria-checked={state.theme === mode}
                  onClick={() => {
                    setState((s) => {
                      const next = { ...s, theme: mode };
                      saveState(next);
                      return next;
                    });
                  }}
                  className={cn(
                    "flex-1 px-3 py-2 rounded border text-sm font-medium",
                    state.theme === mode
                      ? "bg-teal-600 text-white border-teal-600"
                      : "bg-slate-100 text-slate-700 border-slate-200",
                  )}
                >
                  {mode === "light" && <Sun size={14} className="mr-2" />}
                  {mode === "dark" && <Moon size={14} className="mr-2" />}
                  {mode === "high-contrast" && <Eye size={14} className="mr-2" />}
                  {mode.charAt(0).toUpperCase() + mode.slice(1)}
                </button>
              ))}
            </div>
          </section>

          <section className="space-y-2">
            <label className="text-xs font-semibold">{t("Text size", state)}</label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  const sizes: TextSize[] = [100, 125, 150, 200];
                  const idx = sizes.indexOf(state.textSize);
                  const next = sizes[(idx + 1) % sizes.length];
                  setState((s) => {
                    const n = { ...s, textSize: next };
                    saveState(n);
                    return n;
                  });
                }}
                className="px-3 py-1.5 rounded border bg-white text-slate-700 text-sm font-medium shadow-sm"
                aria-label={`Set text size to ${state.textSize}%`}
              >
                {state.textSize}%
              </button>
            </div>
          </section>

          <section className="space-y-2 flex items-center justify-between">
            <label className="text-xs font-semibold">{t("Dyslexia-friendly font", state)}</label>
            <button
              type="button"
              role="switch"
              aria-checked={state.dyslexiaFont}
              onClick={() => {
                setState((s) => {
                  const n = { ...s, dyslexiaFont: !s.dyslexiaFont };
                  saveState(n);
                  return n;
                });
              }}
              className="relative inline-flex w-10 h-6 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <span
                className={cn(
                  "inline-block h-4 w-4 rounded-full bg-white transform transition-transform",
                  state.dyslexiaFont ? "translate-x-4" : "translate-x-1",
                )}
                aria-hidden="true"
              />
            </button>
          </section>

          <section className="space-y-2">
            <label className="text-xs font-semibold">{t("Line spacing", state)}</label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setState((s) => {
                    const n = { ...s, lineSpacing: Math.max(1, s.lineSpacing - 0.25) };
                    saveState(n);
                    return n;
                  });
                }}
                className="p-1.5 rounded border bg-white text-slate-700"
                aria-label="Decrease line spacing"
              >
                <Minus size={14} />
              </button>
              <span className="w-8 text-center text-xs text-slate-500">{state.lineSpacing}</span>
              <button
                type="button"
                onClick={() => {
                  setState((s) => {
                    const n = { ...s, lineSpacing: Math.min(2.5, s.lineSpacing + 0.25) };
                    saveState(n);
                    return n;
                  });
                }}
                className="p-1.5 rounded border bg-white text-slate-700"
                aria-label="Increase line spacing"
              >
                <Plus size={14} />
              </button>
            </div>
          </section>

          <section className="space-y-2">
            <label className="text-xs font-semibold">{t("Letter spacing", state)}</label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setState((s) => {
                    const n = { ...s, letterSpacing: Math.max(-1, s.letterSpacing - 0.5) };
                    saveState(n);
                    return n;
                  });
                }}
                className="p-1.5 rounded border bg-white text-slate-700"
                aria-label="Decrease letter spacing"
              >
                <Minus size={14} />
              </button>
              <span className="w-8 text-center text-xs text-slate-500">{state.letterSpacing}</span>
              <button
                type="button"
                onClick={() => {
                  setState((s) => {
                    const n = { ...s, letterSpacing: Math.min(3, s.letterSpacing + 0.5) };
                    saveState(n);
                    return n;
                  });
                }}
                className="p-1.5 rounded border bg-white text-slate-700"
                aria-label="Increase letter spacing"
              >
                <Plus size={14} />
              </button>
            </div>
          </section>

          <section className="space-y-2 flex items-center justify-between">
            <label className="text-xs font-semibold">{t("Reduce motion", state)}</label>
            <button
              type="button"
              role="switch"
              aria-checked={state.reduceMotion}
              onClick={() => {
                setState((s) => {
                  const n = { ...s, reduceMotion: !s.reduceMotion };
                  saveState(n);
                  return n;
                });
              }}
              className="relative inline-flex w-10 h-6 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <span
                className={cn(
                  "inline-block h-4 w-4 rounded-full bg-white transform transition-transform",
                  state.reduceMotion ? "translate-x-4" : "translate-x-1",
                )}
                aria-hidden="true"
              />
            </button>
          </section>

          <section className="space-y-2 flex items-center justify-between">
            <label className="text-xs font-semibold">{t("Highlight links", state)}</label>
            <button
              type="button"
              role="switch"
              aria-checked={state.highlightLinks}
              onClick={() => {
                setState((s) => {
                  const n = { ...s, highlightLinks: !s.highlightLinks };
                  saveState(n);
                  return n;
                });
              }}
              className="relative inline-flex w-10 h-6 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <span
                className={cn(
                  "inline-block h-4 w-4 rounded-full bg-white transform transition-transform",
                  state.highlightLinks ? "translate-x-4" : "translate-x-1",
                )}
                aria-hidden="true"
              />
            </button>
          </section>

          <section className="space-y-2 flex items-center justify-between">
            <label className="text-xs font-semibold">{t("Focus ring", state)}</label>
            <button
              type="button"
              role="switch"
              aria-checked={state.focusRing}
              onClick={() => {
                setState((s) => {
                  const n = { ...s, focusRing: !s.focusRing };
                  saveState(n);
                  return n;
                });
              }}
              className="relative inline-flex w-10 h-6 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <span
                className={cn(
                  "inline-block h-4 w-4 rounded-full bg-white transform transition-transform",
                  state.focusRing ? "translate-x-4" : "translate-x-1",
                )}
                aria-hidden="true"
              />
            </button>
          </section>

          <section className="space-y-2 flex items-center justify-between">
            <label className="text-xs font-semibold">{t("Read aloud", state)}</label>
            <button
              type="button"
              role="switch"
              aria-checked={state.readAloud}
              onClick={() => {
                setState((s) => {
                  const n = { ...s, readAloud: !s.readAloud };
                  saveState(n);
                  return n;
                });
                if (!state.readAloud) toggleReadAloud();
              }}
              className="relative inline-flex w-10 h-6 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <span
                className={cn(
                  "inline-block h-4 w-4 rounded-full bg-white transform transition-transform",
                  state.readAloud ? "translate-x-4" : "translate-x-1",
                )}
                aria-hidden="true"
              />
            </button>
          </section>

          <section className="space-y-2 flex items-center justify-between">
            <label className="text-xs font-semibold">{t("Plain language", state)}</label>
            <button
              type="button"
              role="switch"
              aria-checked={state.plainLanguage}
              onClick={() => {
                setState((s) => {
                  const n = { ...s, plainLanguage: !s.plainLanguage };
                  saveState(n);
                  return n;
                });
              }}
              className="relative inline-flex w-10 h-6 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <span
                className={cn(
                  "inline-block h-4 w-4 rounded-full bg-white transform transition-transform",
                  state.plainLanguage ? "translate-x-4" : "translate-x-1",
                )}
                aria-hidden="true"
              />
            </button>
          </section>

          <section className="space-y-2">
            <label className="text-xs font-semibold">{t("Language", state)}</label>
            <div className="flex gap-2">
              {(["en", "sw"] as const).map((code) => (
                <button
                  key={code}
                  type="button"
                  role="radio"
                  aria-checked={state.lang === code}
                  onClick={() => {
                    setState((s) => {
                      const n = { ...s, lang: code };
                      saveState(n);
                      return n;
                    });
                  }}
                  className={cn(
                    "flex-1 px-3 py-2 rounded border text-sm font-medium",
                    state.lang === code
                      ? "bg-teal-600 text-white border-teal-600"
                      : "bg-slate-100 text-slate-700 border-slate-200",
                  )}
                >
                  {code === "en" ? t("English", state) : t("Kiswahili", state)}
                </button>
              ))}
            </div>
          </section>

          <button
            type="button"
            onClick={() => {
              setState(DEFAULT_STATE);
              saveState(DEFAULT_STATE);
            }}
            className="w-full py-2 rounded border border-slate-200 bg-white text-slate-600 text-sm font-medium hover:bg-slate-50"
          >
            <RotateCcw size={16} className="mr-2" />
            {t("Reset all", state)}
          </button>
        </div>

        <div className="mt-4 pt-4 border-t border-slate-200 flex items-center justify-between">
          <span className="text-xs text-slate-500">Choices saved in your browser</span>
          <button
            type="button"
            onClick={() => setOpen(false)}
            className="text-sm font-medium text-teal-600 hover:underline"
          >
            {t("Close", state)}
          </button>
        </div>
      </Dialog.Content>
    </Dialog.Root>
  );
}