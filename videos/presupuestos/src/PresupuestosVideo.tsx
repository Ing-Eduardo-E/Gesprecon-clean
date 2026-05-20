import React from "react";
import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import {
  TransitionSeries,
  linearTiming,
} from "@remotion/transitions";
import { wipe } from "@remotion/transitions/wipe";

// ── Constantes ────────────────────────────────────────────────────────────────
export const VIDEO_FPS = 30;
const TRANSITION_FRAMES = 20;
const AUDIO_DELAY_FRAMES = 15;

// ── Tipos ─────────────────────────────────────────────────────────────────────
type SceneId =
  | "intro"
  | "concepto"
  | "dashboard"
  | "crear-ingresos"
  | "crear-gastos"
  | "aprobar"
  | "desaprobar"
  | "exportar"
  | "cierre";

type SceneDurations = Record<SceneId, number>;
type AudioSrcs = Partial<Record<SceneId, string>>;

export type VideoProps = {
  sceneDurations: SceneDurations;
  audioSrcs: AudioSrcs;
};

export const DEFAULT_SCENE_DURATIONS: SceneDurations = {
  intro: 210,
  concepto: 840,
  dashboard: 660,
  "crear-ingresos": 750,
  "crear-gastos": 660,
  aprobar: 600,
  desaprobar: 540,
  exportar: 540,
  cierre: 210,
};

const SCENE_IDS: SceneId[] = [
  "intro",
  "concepto",
  "dashboard",
  "crear-ingresos",
  "crear-gastos",
  "aprobar",
  "desaprobar",
  "exportar",
  "cierre",
];

export const VIDEO_DURATION_FRAMES =
  Object.values(DEFAULT_SCENE_DURATIONS).reduce((a, b) => a + b, 0) -
  (SCENE_IDS.length - 1) * TRANSITION_FRAMES;

// ── calculateMetadata ─────────────────────────────────────────────────────────
export const calculateMetadata: CalculateMetadataFunction<VideoProps> = async () => {
  const durations = { ...DEFAULT_SCENE_DURATIONS };
  const audioSrcs: AudioSrcs = {};

  try {
    const resp = await fetch(staticFile("voiceover/durations.json"));
    if (resp.ok) {
      const json: Record<string, number> = await resp.json();
      for (const id of SCENE_IDS) {
        if (json[id]) {
          durations[id] = Math.ceil(json[id] * VIDEO_FPS) + AUDIO_DELAY_FRAMES + 20;
        }
      }
    }
  } catch { }

  await Promise.all(
    SCENE_IDS.map(async (id) => {
      try {
        const r = await fetch(staticFile(`voiceover/${id}.wav`));
        if (r.ok) audioSrcs[id] = `voiceover/${id}.wav`;
      } catch { }
    })
  );

  const totalFrames =
    Object.values(durations).reduce((a, b) => a + b, 0) -
    (SCENE_IDS.length - 1) * TRANSITION_FRAMES;

  return { durationInFrames: totalFrames, props: { sceneDurations: durations, audioSrcs } };
};

// ── Paleta de colores ─────────────────────────────────────────────────────────
const C = {
  bg: "#0d1117",
  bgCard: "#161b22",
  bgInset: "#1c2128",
  border: "#30363d",
  text: "#e6edf3",
  textSecondary: "#8b949e",
  textMuted: "#6e7681",
  green: "#3fb950",
  greenDim: "#238636",
  greenBg: "#0d2b0e",
  red: "#f85149",
  redDim: "#da3633",
  redBg: "#2d0c0a",
  blue: "#58a6ff",
  blueDim: "#1f6feb",
  blueBg: "#0c1f3d",
  amber: "#d29922",
  amberBg: "#2b1f00",
  accent: "#79c0ff",
  indigo: "#a5b4fc",
};

// ── Helpers de animación ──────────────────────────────────────────────────────
function useFadeIn(delay = 0, duration = 20) {
  const frame = useCurrentFrame();
  return interpolate(frame, [delay, delay + duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
}

function useSlideUp(delay = 0, duration = 25, distance = 30) {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [delay, delay + duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const eased = progress < 0.5
    ? 2 * progress * progress
    : -1 + (4 - 2 * progress) * progress;
  return distance * (1 - eased);
}

// ── Componente base de escena ─────────────────────────────────────────────────
function SceneWrapper({
  children,
  audioSrc,
  accentColor = C.blue,
}: {
  children: React.ReactNode;
  audioSrc?: string;
  accentColor?: string;
}) {
  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: "'Segoe UI', system-ui, sans-serif" }}>
      {/* Línea de acento superior */}
      <div style={{
        position: "absolute", top: 0, left: 0, right: 0, height: 3,
        background: `linear-gradient(90deg, ${accentColor}00, ${accentColor}, ${accentColor}00)`,
      }} />
      {/* Grid de fondo sutil */}
      <div style={{
        position: "absolute", inset: 0,
        backgroundImage: `linear-gradient(${C.border}20 1px, transparent 1px), linear-gradient(90deg, ${C.border}20 1px, transparent 1px)`,
        backgroundSize: "40px 40px",
      }} />
      {/* Contenido */}
      <div style={{ position: "relative", zIndex: 1, height: "100%", display: "flex", flexDirection: "column" }}>
        {children}
      </div>
      {/* Audio narración */}
      {audioSrc && (
        <Sequence from={AUDIO_DELAY_FRAMES}>
          <Audio src={staticFile(audioSrc)} />
        </Sequence>
      )}
    </AbsoluteFill>
  );
}

// ── Chip de etiqueta ──────────────────────────────────────────────────────────
function Chip({ label, color }: { label: string; color: string }) {
  return (
    <span style={{
      display: "inline-block",
      padding: "2px 10px",
      borderRadius: 4,
      border: `1px solid ${color}60`,
      background: `${color}18`,
      color,
      fontSize: 11,
      fontFamily: "monospace",
      letterSpacing: "0.05em",
    }}>{label}</span>
  );
}

// ── Card de información ───────────────────────────────────────────────────────
function InfoCard({
  icon, title, items, color, delay = 0,
}: {
  icon: string; title: string; items: string[]; color: string; delay?: number;
}) {
  const opacity = useFadeIn(delay, 20);
  const translateY = useSlideUp(delay, 25);
  return (
    <div style={{
      opacity, transform: `translateY(${translateY}px)`,
      background: C.bgCard,
      border: `1px solid ${color}40`,
      borderRadius: 8,
      padding: "16px 20px",
      flex: 1,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 12 }}>
        <span style={{ fontSize: 22 }}>{icon}</span>
        <span style={{ color, fontWeight: 700, fontSize: 14, letterSpacing: "0.05em", textTransform: "uppercase", fontFamily: "monospace" }}>{title}</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {items.map((item, i) => (
          <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 8 }}>
            <span style={{ color: `${color}80`, fontSize: 12, marginTop: 2 }}>▸</span>
            <span style={{ color: C.textSecondary, fontSize: 13, lineHeight: 1.5 }}>{item}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Fila de stat ──────────────────────────────────────────────────────────────
function StatRow({ label, value, color, delay = 0 }: { label: string; value: string; color: string; delay?: number }) {
  const opacity = useFadeIn(delay, 18);
  return (
    <div style={{ opacity, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "10px 16px", background: C.bgInset, borderRadius: 6, border: `1px solid ${C.border}` }}>
      <span style={{ color: C.textSecondary, fontSize: 13, fontFamily: "monospace" }}>{label}</span>
      <span style={{ color, fontSize: 15, fontWeight: 700, fontFamily: "monospace" }}>{value}</span>
    </div>
  );
}

// ── Fila de proceso ───────────────────────────────────────────────────────────
function StepRow({ num, text, color, delay = 0 }: { num: number; text: string; color: string; delay?: number }) {
  const opacity = useFadeIn(delay, 18);
  const translateX = interpolate(
    useCurrentFrame(),
    [delay, delay + 22],
    [-20, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  return (
    <div style={{ opacity, transform: `translateX(${translateX}px)`, display: "flex", alignItems: "center", gap: 14, padding: "10px 16px", background: C.bgCard, borderRadius: 6, border: `1px solid ${C.border}` }}>
      <div style={{ width: 28, height: 28, borderRadius: "50%", background: `${color}22`, border: `2px solid ${color}`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
        <span style={{ color, fontSize: 13, fontWeight: 800, fontFamily: "monospace" }}>{num}</span>
      </div>
      <span style={{ color: C.text, fontSize: 14, lineHeight: 1.5 }}>{text}</span>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// ESCENAS
// ══════════════════════════════════════════════════════════════════════════════

// ── Intro ─────────────────────────────────────────────────────────────────────
function SceneIntro({ audioSrc }: { audioSrc?: string }) {
  const frame = useCurrentFrame();
  const logoOpacity = interpolate(frame, [0, 30], [0, 1], { extrapolateRight: "clamp" });
  const titleOpacity = interpolate(frame, [20, 50], [0, 1], { extrapolateRight: "clamp" });
  const titleY = interpolate(frame, [20, 50], [40, 0], { extrapolateRight: "clamp" });
  const subtitleOpacity = interpolate(frame, [45, 70], [0, 1], { extrapolateRight: "clamp" });
  const chipOpacity = interpolate(frame, [65, 90], [0, 1], { extrapolateRight: "clamp" });

  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.blue}>
      {/* Glow central */}
      <div style={{
        position: "absolute", top: "30%", left: "50%", transform: "translate(-50%, -50%)",
        width: 600, height: 300,
        background: `radial-gradient(ellipse, ${C.blue}18 0%, transparent 70%)`,
        pointerEvents: "none",
      }} />
      <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 20, padding: 60 }}>
        {/* Logo sistema */}
        <div style={{ opacity: logoOpacity, display: "flex", alignItems: "center", gap: 14 }}>
          <div style={{ width: 52, height: 52, background: `linear-gradient(135deg, ${C.blue}, ${C.indigo})`, borderRadius: 12, display: "flex", alignItems: "center", justifyContent: "center", boxShadow: `0 0 30px ${C.blue}40` }}>
            <span style={{ fontSize: 26 }}>📊</span>
          </div>
          <span style={{ color: C.accent, fontSize: 20, fontWeight: 800, fontFamily: "monospace", letterSpacing: "0.15em" }}>GESPRECON</span>
        </div>

        {/* Título principal */}
        <div style={{ opacity: titleOpacity, transform: `translateY(${titleY}px)`, textAlign: "center" }}>
          <h1 style={{ margin: 0, fontSize: 48, fontWeight: 800, color: C.text, lineHeight: 1.2 }}>
            Presupuestos de
          </h1>
          <h1 style={{ margin: 0, fontSize: 48, fontWeight: 800, lineHeight: 1.2 }}>
            <span style={{ color: C.green }}>Ingresos</span>
            <span style={{ color: C.textMuted, margin: "0 16px" }}>&</span>
            <span style={{ color: C.red }}>Gastos</span>
          </h1>
        </div>

        {/* Subtítulo */}
        <p style={{ opacity: subtitleOpacity, margin: 0, color: C.textSecondary, fontSize: 18, textAlign: "center", maxWidth: 560 }}>
          Módulo Presupuestal · Clasificación CCPET
        </p>

        {/* Chips */}
        <div style={{ opacity: chipOpacity, display: "flex", gap: 12, marginTop: 10 }}>
          <Chip label="RUBROS PRESUPUESTALES" color={C.blue} />
          <Chip label="CCPET" color={C.amber} />
          <Chip label="VIGENCIA FISCAL" color={C.green} />
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Concepto ──────────────────────────────────────────────────────────────────
function SceneConcepto({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.amber}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 24 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="CONCEPTO" color={C.amber} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>¿Qué son los Rubros Presupuestales?</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Clasificación según el Catálogo CCPET para entidades territoriales colombianas</p>
        </div>

        {/* Definición */}
        <div style={{ opacity: useFadeIn(10, 20), background: C.bgCard, border: `1px solid ${C.amber}40`, borderRadius: 8, padding: "14px 20px" }}>
          <p style={{ margin: 0, color: C.text, fontSize: 14, lineHeight: 1.7 }}>
            Los rubros presupuestales son las <span style={{ color: C.amber, fontWeight: 700 }}>líneas de clasificación</span> del presupuesto de una entidad pública. Cada rubro corresponde a una <span style={{ color: C.accent }}>cuenta del CCPET</span> (Catálogo de Clasificación Presupuestal de Entidades Territoriales) y tiene un valor inicial aprobado para la vigencia fiscal.
          </p>
        </div>

        {/* Dos columnas */}
        <div style={{ display: "flex", gap: 20, flex: 1 }}>
          <InfoCard
            icon="📈"
            title="Ingresos"
            color={C.green}
            delay={20}
            items={[
              "Ingresos Corrientes (tributarios y no tributarios)",
              "Recursos de Capital (crédito, excedentes)",
              "Fondos Especiales (destinación específica)",
              "Transferencias del nivel nacional",
            ]}
          />
          <InfoCard
            icon="📉"
            title="Gastos"
            color={C.red}
            delay={30}
            items={[
              "Gastos de Funcionamiento (nómina, servicios)",
              "Gastos de Inversión (proyectos, obra pública)",
              "Servicio de la Deuda (capital, intereses)",
              "Transferencias a otras entidades",
            ]}
          />
        </div>

        {/* Regla de equilibrio */}
        <div style={{ opacity: useFadeIn(50, 20), display: "flex", alignItems: "center", gap: 14, background: C.bgInset, border: `1px solid ${C.blue}40`, borderRadius: 8, padding: "12px 20px" }}>
          <span style={{ fontSize: 20 }}>⚖️</span>
          <p style={{ margin: 0, color: C.textSecondary, fontSize: 13, lineHeight: 1.6 }}>
            <span style={{ color: C.green, fontWeight: 700 }}>Total Ingresos</span> debe ser igual a <span style={{ color: C.red, fontWeight: 700 }}>Total Gastos</span> para tener un presupuesto balanceado. El sistema valida este equilibrio antes de aprobar.
          </p>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Dashboard ─────────────────────────────────────────────────────────────────
function SceneDashboard({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.blue}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="PANEL PRINCIPAL" color={C.blue} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>Dashboard de Rubros Presupuestales</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Vista consolidada de ingresos, gastos y estado de aprobación</p>
        </div>

        {/* Barra de resumen */}
        <div style={{ opacity: useFadeIn(10, 20), background: C.bgCard, border: `1px solid ${C.border}`, borderRadius: 8, padding: "16px 24px", display: "flex", gap: 40, alignItems: "center" }}>
          {[
            { label: "VIGENCIA FISCAL", value: "2025", color: C.blue },
            { label: "TOTAL INGRESOS", value: "$1.250.000.000", color: C.green },
            { label: "TOTAL GASTOS", value: "$1.250.000.000", color: C.red },
            { label: "BALANCE", value: "$0", color: C.text },
          ].map(({ label, value, color }) => (
            <div key={label} style={{ display: "flex", flexDirection: "column", gap: 2 }}>
              <span style={{ color: C.textMuted, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em" }}>{label}</span>
              <span style={{ color, fontSize: 18, fontWeight: 700, fontFamily: "monospace" }}>{value}</span>
            </div>
          ))}
          <div style={{ marginLeft: "auto", background: `${C.green}22`, border: `1px solid ${C.green}60`, borderRadius: 6, padding: "6px 14px", display: "flex", gap: 6, alignItems: "center" }}>
            <span style={{ color: C.green, fontSize: 13 }}>✓</span>
            <span style={{ color: C.green, fontSize: 12, fontFamily: "monospace" }}>Balanceado</span>
          </div>
        </div>

        {/* Cards de acción */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
          {[
            { icon: "📈", title: "INGRESOS", desc: "Gestión de rubros de ingresos", count: "24 Rubros", total: "$1.250.000.000", color: C.green, status: "Pendiente", delay: 20 },
            { icon: "📉", title: "GASTOS", desc: "Gestión de rubros de gastos", count: "38 Rubros", total: "$1.250.000.000", color: C.red, status: "Pendiente", delay: 25 },
          ].map(({ icon, title, desc, count, total, color, status, delay }) => {
            const opacity = useFadeIn(delay, 20);
            return (
              <div key={title} style={{ opacity, background: C.bgCard, border: `1px solid ${color}30`, borderRadius: 8, overflow: "hidden" }}>
                <div style={{ padding: "14px 18px", borderBottom: `1px solid ${C.border}`, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <div style={{ width: 36, height: 36, background: `${color}18`, borderRadius: 8, display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <span style={{ fontSize: 18 }}>{icon}</span>
                    </div>
                    <div>
                      <div style={{ color, fontWeight: 700, fontSize: 13, fontFamily: "monospace" }}>{title}</div>
                      <div style={{ color: C.textMuted, fontSize: 12 }}>{desc}</div>
                    </div>
                  </div>
                  <span style={{ background: `${C.border}`, color: C.textSecondary, fontSize: 11, fontFamily: "monospace", padding: "2px 10px", borderRadius: 20, border: `1px solid ${C.border}` }}>{status}</span>
                </div>
                <div style={{ padding: "14px 18px", display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                  <div style={{ background: `${color}12`, borderRadius: 6, padding: "10px 12px" }}>
                    <div style={{ color, fontSize: 16, fontWeight: 700, fontFamily: "monospace" }}>{count.split(" ")[0]}</div>
                    <div style={{ color: `${color}90`, fontSize: 11, fontFamily: "monospace" }}>Rubros activos</div>
                  </div>
                  <div style={{ background: `${color}12`, borderRadius: 6, padding: "10px 12px" }}>
                    <div style={{ color, fontSize: 13, fontWeight: 700, fontFamily: "monospace" }}>{total}</div>
                    <div style={{ color: `${color}90`, fontSize: 11, fontFamily: "monospace" }}>Total inicial</div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Info CCPET */}
        <div style={{ opacity: useFadeIn(40, 20), background: C.bgInset, border: `1px solid ${C.border}`, borderRadius: 8, padding: "12px 20px", display: "flex", gap: 12, alignItems: "center" }}>
          <span style={{ fontSize: 18 }}>🗂️</span>
          <p style={{ margin: 0, color: C.textSecondary, fontSize: 13, lineHeight: 1.6 }}>
            Los rubros se clasifican según el <span style={{ color: C.accent }}>catálogo CCPET</span>. El sistema valida automáticamente la homologación de cada rubro al código CCPET correspondiente, garantizando la correcta clasificación presupuestal.
          </p>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Crear Ingresos ────────────────────────────────────────────────────────────
function SceneCrearIngresos({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.green}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="INGRESOS" color={C.green} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>Crear Rubros de Ingresos</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Registre los rubros de ingresos clasificados según el catálogo CCPET</p>
        </div>

        <div style={{ display: "flex", gap: 20, flex: 1 }}>
          {/* Panel izquierdo: Pasos */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ opacity: useFadeIn(10, 18), color: C.textMuted, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em", marginBottom: 4 }}>PROCESO DE CREACIÓN</div>
            {[
              { num: 1, text: "Seleccione el código CCPET del rubro (ej: 1.1.01 — Ingresos Tributarios)", delay: 12 },
              { num: 2, text: "Ingrese el nombre descriptivo y el valor inicial del rubro para la vigencia", delay: 22 },
              { num: 3, text: "Para rubros importados en CSV: use la plantilla de homologación CCPET", delay: 32 },
              { num: 4, text: "Verifique que la suma de todos los ingresos cuadre con el presupuesto previsto", delay: 42 },
            ].map(({ num, text, delay }) => (
              <StepRow key={num} num={num} text={text} color={C.green} delay={delay} />
            ))}
          </div>

          {/* Panel derecho: Categorías CCPET */}
          <div style={{ width: 320, display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ opacity: useFadeIn(10, 18), color: C.textMuted, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em", marginBottom: 4 }}>CATEGORÍAS CCPET — INGRESOS</div>
            {[
              { code: "1.1", name: "Ingresos Corrientes", sub: "Tributarios y no tributarios", delay: 15 },
              { code: "1.2", name: "Recursos de Capital", sub: "Crédito, rendimientos", delay: 25 },
              { code: "1.3", name: "Fondos Especiales", sub: "Destinación específica", delay: 35 },
              { code: "1.4", name: "Transferencias", sub: "Sistema General de Part.", delay: 45 },
            ].map(({ code, name, sub, delay }) => {
              const opacity = useFadeIn(delay, 18);
              return (
                <div key={code} style={{ opacity, background: C.bgCard, border: `1px solid ${C.green}30`, borderRadius: 6, padding: "10px 14px", display: "flex", gap: 12, alignItems: "center" }}>
                  <span style={{ color: C.green, fontWeight: 700, fontSize: 12, fontFamily: "monospace", minWidth: 36 }}>{code}</span>
                  <div>
                    <div style={{ color: C.text, fontSize: 13, fontWeight: 600 }}>{name}</div>
                    <div style={{ color: C.textMuted, fontSize: 11 }}>{sub}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Nota importación */}
        <div style={{ opacity: useFadeIn(55, 20), background: `${C.green}12`, border: `1px solid ${C.green}40`, borderRadius: 8, padding: "12px 20px", display: "flex", gap: 10, alignItems: "center" }}>
          <span style={{ fontSize: 16 }}>💡</span>
          <p style={{ margin: 0, color: C.textSecondary, fontSize: 13, lineHeight: 1.6 }}>
            Puede crear rubros <span style={{ color: C.green, fontWeight: 700 }}>manualmente</span> o importar desde un archivo <span style={{ color: C.accent }}>CSV</span> con homologación automática al catálogo CCPET. El sistema valida cada código antes de registrar.
          </p>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Crear Gastos ──────────────────────────────────────────────────────────────
function SceneCrearGastos({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.red}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="GASTOS" color={C.red} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>Crear Rubros de Gastos</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Registre los rubros de gastos con su clasificación funcional y CCPET</p>
        </div>

        <div style={{ display: "flex", gap: 20, flex: 1 }}>
          {/* Panel izquierdo: Pasos */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ opacity: useFadeIn(10, 18), color: C.textMuted, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em", marginBottom: 4 }}>PROCESO DE CREACIÓN</div>
            {[
              { num: 1, text: "Seleccione el tipo de gasto: Funcionamiento, Inversión o Servicio de Deuda", delay: 12 },
              { num: 2, text: "Elija el código CCPET correspondiente y asigne el valor inicial del rubro", delay: 22 },
              { num: 3, text: "Los rubros de inversión deben estar vinculados a un proyecto registrado", delay: 32 },
              { num: 4, text: "Los CDPs y RPs se crearán posteriormente sobre estos rubros aprobados", delay: 42 },
            ].map(({ num, text, delay }) => (
              <StepRow key={num} num={num} text={text} color={C.red} delay={delay} />
            ))}
          </div>

          {/* Panel derecho: Categorías */}
          <div style={{ width: 320, display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ opacity: useFadeIn(10, 18), color: C.textMuted, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em", marginBottom: 4 }}>CATEGORÍAS CCPET — GASTOS</div>
            {[
              { code: "2.1", name: "Gastos de Funcionamiento", sub: "Nómina, servicios generales", delay: 15 },
              { code: "2.2", name: "Gastos de Inversión", sub: "Proyectos, obra pública", delay: 25 },
              { code: "2.3", name: "Servicio de la Deuda", sub: "Capital e intereses", delay: 35 },
              { code: "2.4", name: "Transferencias", sub: "A otras entidades públicas", delay: 45 },
            ].map(({ code, name, sub, delay }) => {
              const opacity = useFadeIn(delay, 18);
              return (
                <div key={code} style={{ opacity, background: C.bgCard, border: `1px solid ${C.red}30`, borderRadius: 6, padding: "10px 14px", display: "flex", gap: 12, alignItems: "center" }}>
                  <span style={{ color: C.red, fontWeight: 700, fontSize: 12, fontFamily: "monospace", minWidth: 36 }}>{code}</span>
                  <div>
                    <div style={{ color: C.text, fontSize: 13, fontWeight: 600 }}>{name}</div>
                    <div style={{ color: C.textMuted, fontSize: 11 }}>{sub}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Nota importante */}
        <div style={{ opacity: useFadeIn(55, 20), background: `${C.red}12`, border: `1px solid ${C.red}40`, borderRadius: 8, padding: "12px 20px", display: "flex", gap: 10, alignItems: "center" }}>
          <span style={{ fontSize: 16 }}>⚠️</span>
          <p style={{ margin: 0, color: C.textSecondary, fontSize: 13, lineHeight: 1.6 }}>
            Solo los rubros tipo <span style={{ color: C.accent, fontWeight: 700 }}>"cuenta final" (hoja)</span> tienen saldo disponible para comprometer. Los rubros padre acumulan el saldo de sus hijos y <span style={{ color: C.red }}>no admiten CDPs directos</span>.
          </p>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Aprobar ───────────────────────────────────────────────────────────────────
function SceneAprobar({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.blue}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="APROBACIÓN" color={C.blue} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>Aprobar Presupuesto General</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Valida y bloquea tanto el presupuesto de Ingresos como el de Gastos</p>
        </div>

        {/* Requisitos */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14 }}>
          {[
            { icon: "📈", label: "Ingresos registrados", desc: "Al menos un rubro de ingresos activo", color: C.green, delay: 15 },
            { icon: "📉", label: "Gastos registrados", desc: "Al menos un rubro de gastos activo", color: C.red, delay: 25 },
            { icon: "⚖️", label: "Presupuesto balanceado", desc: "Total Ingresos = Total Gastos", color: C.amber, delay: 35 },
          ].map(({ icon, label, desc, color, delay }) => {
            const opacity = useFadeIn(delay, 20);
            return (
              <div key={label} style={{ opacity, background: C.bgCard, border: `1px solid ${color}40`, borderRadius: 8, padding: "16px 18px", display: "flex", flexDirection: "column", gap: 8, alignItems: "center", textAlign: "center" }}>
                <span style={{ fontSize: 26 }}>{icon}</span>
                <span style={{ color, fontSize: 13, fontWeight: 700 }}>{label}</span>
                <span style={{ color: C.textMuted, fontSize: 12, lineHeight: 1.5 }}>{desc}</span>
              </div>
            );
          })}
        </div>

        {/* Efectos de la aprobación */}
        <div style={{ opacity: useFadeIn(40, 20) }}>
          <div style={{ color: C.textMuted, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em", marginBottom: 10 }}>EFECTOS DE LA APROBACIÓN</div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {[
              { text: "Los rubros quedan bloqueados — no se pueden crear ni eliminar rubros nuevos", color: C.blue, delay: 42 },
              { text: "El módulo de CDPs puede comenzar a comprometer sobre los rubros aprobados", color: C.green, delay: 50 },
              { text: "Las proyecciones de ingresos se sincronizan automáticamente con los rubros", color: C.green, delay: 58 },
              { text: "El presupuesto aprobado es la base para el seguimiento de la ejecución", color: C.blue, delay: 66 },
            ].map(({ text, color, delay }) => {
              const opacity = useFadeIn(delay, 18);
              return (
                <div key={text} style={{ opacity, display: "flex", alignItems: "flex-start", gap: 10, padding: "9px 14px", background: C.bgInset, borderRadius: 6, border: `1px solid ${C.border}` }}>
                  <span style={{ color, fontSize: 14, marginTop: 1 }}>✓</span>
                  <span style={{ color: C.textSecondary, fontSize: 13, lineHeight: 1.5 }}>{text}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Botón visual */}
        <div style={{ opacity: useFadeIn(65, 20) }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14, background: `${C.blue}18`, border: `2px solid ${C.blue}60`, borderRadius: 8, padding: "14px 22px" }}>
            <span style={{ fontSize: 22 }}>🔒</span>
            <div>
              <div style={{ color: C.blue, fontWeight: 700, fontSize: 14 }}>Aprobar Presupuesto General</div>
              <div style={{ color: C.textMuted, fontSize: 12 }}>Requiere permiso de aprobación presupuestal</div>
            </div>
            <div style={{ marginLeft: "auto", background: `linear-gradient(90deg, ${C.blue}, ${C.indigo})`, color: "white", padding: "8px 20px", borderRadius: 6, fontSize: 13, fontWeight: 700 }}>
              Aprobar
            </div>
          </div>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Desaprobar ────────────────────────────────────────────────────────────────
function SceneDesaprobar({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.amber}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="DESAPROBACIÓN" color={C.amber} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>Desaprobar para Modificaciones</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Permite reabrir el presupuesto para agregar o modificar rubros</p>
        </div>

        <div style={{ display: "flex", gap: 20, flex: 1 }}>
          {/* Cuándo se puede */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ opacity: useFadeIn(10, 18), color: C.green, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em" }}>✅ SE PUEDE DESAPROBAR CUANDO...</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {[
                { text: "INGRESOS: No hay recaudos registrados (ejecutado = $0)", delay: 15 },
                { text: "GASTOS: No hay CDPs certificados activos sobre los rubros", delay: 25 },
                { text: "GASTOS: No hay Registros Presupuestales expedidos (ejecutado = $0)", delay: 35 },
              ].map(({ text, delay }) => {
                const opacity = useFadeIn(delay, 18);
                return (
                  <div key={text} style={{ opacity, display: "flex", gap: 10, padding: "10px 14px", background: `${C.green}10`, borderRadius: 6, border: `1px solid ${C.green}30` }}>
                    <span style={{ color: C.green, fontSize: 14 }}>✓</span>
                    <span style={{ color: C.textSecondary, fontSize: 13, lineHeight: 1.5 }}>{text}</span>
                  </div>
                );
              })}
            </div>

            <div style={{ opacity: useFadeIn(40, 18), color: C.red, fontSize: 11, fontFamily: "monospace", letterSpacing: "0.05em", marginTop: 8 }}>✗ NO SE PUEDE DESAPROBAR CUANDO...</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {[
                { text: "Existen CDPs certificados activos sobre rubros de gastos", delay: 45 },
                { text: "Hay RPs expedidos o pagos realizados contra los rubros", delay: 53 },
              ].map(({ text, delay }) => {
                const opacity = useFadeIn(delay, 18);
                return (
                  <div key={text} style={{ opacity, display: "flex", gap: 10, padding: "10px 14px", background: `${C.red}10`, borderRadius: 6, border: `1px solid ${C.red}30` }}>
                    <span style={{ color: C.red, fontSize: 14 }}>✗</span>
                    <span style={{ color: C.textSecondary, fontSize: 13, lineHeight: 1.5 }}>{text}</span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Nota */}
          <div style={{ width: 280, display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ opacity: useFadeIn(15, 18), background: C.bgCard, border: `1px solid ${C.amber}40`, borderRadius: 8, padding: "16px" }}>
              <div style={{ color: C.amber, fontWeight: 700, fontSize: 13, marginBottom: 8 }}>⚠️ Flujo de trabajo</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {["Desaprobar presupuesto", "Modificar/agregar rubros", "Verificar equilibrio", "Volver a aprobar"].map((step, i) => {
                  const opacity = useFadeIn(20 + i * 10, 18);
                  return (
                    <div key={step} style={{ opacity, display: "flex", alignItems: "center", gap: 8 }}>
                      <div style={{ width: 22, height: 22, background: `${C.amber}22`, border: `1px solid ${C.amber}`, borderRadius: 4, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                        <span style={{ color: C.amber, fontSize: 11, fontWeight: 700 }}>{i + 1}</span>
                      </div>
                      <span style={{ color: C.textSecondary, fontSize: 12 }}>{step}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div style={{ opacity: useFadeIn(60, 18), background: `${C.red}10`, border: `1px solid ${C.red}40`, borderRadius: 8, padding: "14px 16px" }}>
              <div style={{ color: C.red, fontWeight: 700, fontSize: 12, marginBottom: 6 }}>🔴 Acción irreversible temporal</div>
              <p style={{ margin: 0, color: C.textMuted, fontSize: 12, lineHeight: 1.6 }}>
                La desaprobación deshabilita temporalmente la ejecución presupuestal. Recuerde volver a aprobar después de los cambios.
              </p>
            </div>
          </div>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Exportar ──────────────────────────────────────────────────────────────────
function SceneExportar({ audioSrc }: { audioSrc?: string }) {
  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.indigo}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "40px 60px", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Chip label="EXPORTACIÓN" color={C.indigo} />
          <h2 style={{ margin: "8px 0 0", fontSize: 32, fontWeight: 800, color: C.text }}>Exportar a Excel</h2>
          <p style={{ margin: "6px 0 0", color: C.textSecondary, fontSize: 14 }}>Descargue los rubros en formato Excel para análisis y archivo oficial</p>
        </div>

        {/* Dos opciones */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, flex: 1 }}>
          {[
            {
              icon: "📈", title: "Exportar Ingresos", color: C.green, delay: 15,
              desc: "Descarga los rubros de ingresos con su clasificación CCPET, código, nombre y valor inicial.",
              features: ["Código y nombre del rubro CCPET", "Valor inicial de la vigencia", "Compatible con importación en otras vigencias"],
              cond: "Disponible cuando los ingresos están aprobados",
            },
            {
              icon: "📉", title: "Exportar Gastos", color: C.red, delay: 25,
              desc: "Descarga los rubros de gastos con jerarquía funcional y clasificación CCPET.",
              features: ["Jerarquía completa (padre → hijo)", "Código y tipo de gasto (F/I/SD)", "Valor inicial y disponible actual"],
              cond: "Disponible cuando los gastos están aprobados",
            },
          ].map(({ icon, title, color, delay, desc, features, cond }) => {
            const opacity = useFadeIn(delay, 20);
            return (
              <div key={title} style={{ opacity, background: C.bgCard, border: `1px solid ${color}40`, borderRadius: 8, padding: "20px 22px", display: "flex", flexDirection: "column", gap: 12 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <span style={{ fontSize: 28 }}>{icon}</span>
                  <div>
                    <div style={{ color, fontWeight: 700, fontSize: 15 }}>{title}</div>
                    <div style={{ color: C.textMuted, fontSize: 12 }}>Formato .xlsx</div>
                  </div>
                </div>
                <p style={{ margin: 0, color: C.textSecondary, fontSize: 13, lineHeight: 1.6 }}>{desc}</p>
                <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                  {features.map((f, i) => (
                    <div key={i} style={{ display: "flex", gap: 8, alignItems: "flex-start" }}>
                      <span style={{ color: `${color}80`, fontSize: 11, marginTop: 3 }}>•</span>
                      <span style={{ color: C.textMuted, fontSize: 12 }}>{f}</span>
                    </div>
                  ))}
                </div>
                <div style={{ marginTop: "auto", background: `${color}12`, borderRadius: 6, padding: "6px 12px" }}>
                  <span style={{ color: `${color}90`, fontSize: 11, fontFamily: "monospace" }}>{cond}</span>
                </div>
              </div>
            );
          })}
        </div>

        {/* Exportar consolidado */}
        <div style={{ opacity: useFadeIn(40, 20), background: `${C.blue}12`, border: `2px solid ${C.blue}50`, borderRadius: 8, padding: "16px 22px", display: "flex", alignItems: "center", gap: 16 }}>
          <span style={{ fontSize: 26 }}>📋</span>
          <div style={{ flex: 1 }}>
            <div style={{ color: C.blue, fontWeight: 700, fontSize: 14 }}>Exportar Presupuesto Consolidado</div>
            <div style={{ color: C.textSecondary, fontSize: 13, marginTop: 4, lineHeight: 1.5 }}>
              Genera un Excel con <span style={{ color: C.accent }}>ingresos y gastos</span> en un solo archivo, con jerarquía completa y sumas acumuladas en cuentas padre. Disponible cuando ambos presupuestos están aprobados.
            </div>
          </div>
          <div style={{ background: `linear-gradient(90deg, ${C.blue}, ${C.indigo})`, color: "white", padding: "10px 20px", borderRadius: 6, fontSize: 13, fontWeight: 700, whiteSpace: "nowrap" }}>
            📥 Exportar Excel
          </div>
        </div>
      </div>
    </SceneWrapper>
  );
}

// ── Cierre ────────────────────────────────────────────────────────────────────
function SceneCierre({ audioSrc }: { audioSrc?: string }) {
  const frame = useCurrentFrame();
  const opacity1 = interpolate(frame, [0, 25], [0, 1], { extrapolateRight: "clamp" });
  const opacity2 = interpolate(frame, [20, 45], [0, 1], { extrapolateRight: "clamp" });
  const opacity3 = interpolate(frame, [40, 65], [0, 1], { extrapolateRight: "clamp" });

  return (
    <SceneWrapper audioSrc={audioSrc} accentColor={C.accent}>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 24, padding: 60 }}>
        {/* Glow */}
        <div style={{
          position: "absolute", top: "40%", left: "50%", transform: "translate(-50%, -50%)",
          width: 500, height: 250,
          background: `radial-gradient(ellipse, ${C.green}15 0%, ${C.blue}10 50%, transparent 70%)`,
          pointerEvents: "none",
        }} />

        <div style={{ opacity: opacity1, display: "flex", alignItems: "center", gap: 14, position: "relative" }}>
          <div style={{ width: 52, height: 52, background: `linear-gradient(135deg, ${C.green}, ${C.blue})`, borderRadius: 12, display: "flex", alignItems: "center", justifyContent: "center" }}>
            <span style={{ fontSize: 26 }}>📊</span>
          </div>
          <span style={{ color: C.accent, fontSize: 20, fontWeight: 800, fontFamily: "monospace", letterSpacing: "0.15em" }}>GESPRECON</span>
        </div>

        <div style={{ opacity: opacity2, textAlign: "center", position: "relative" }}>
          <h2 style={{ margin: 0, fontSize: 36, fontWeight: 800, color: C.text }}>Módulo completado</h2>
          <p style={{ margin: "10px 0 0", color: C.textSecondary, fontSize: 16 }}>
            Ya conoce el flujo completo de Presupuestos de{" "}
            <span style={{ color: C.green }}>Ingresos</span> y{" "}
            <span style={{ color: C.red }}>Gastos</span>
          </p>
        </div>

        <div style={{ opacity: opacity3, display: "flex", gap: 14, flexWrap: "wrap", justifyContent: "center", position: "relative" }}>
          {[
            { label: "RUBROS CCPET", color: C.blue },
            { label: "CLASIFICACIÓN", color: C.amber },
            { label: "APROBACIÓN", color: C.green },
            { label: "EXPORTACIÓN", color: C.indigo },
          ].map(({ label, color }) => (
            <Chip key={label} label={label} color={color} />
          ))}
        </div>
      </div>
    </SceneWrapper>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// COMPONENTE PRINCIPAL
// ══════════════════════════════════════════════════════════════════════════════
const TIMING = linearTiming({ durationInFrames: TRANSITION_FRAMES });

export function PresupuestosVideo({ sceneDurations, audioSrcs }: VideoProps) {
  return (
    <AbsoluteFill>
      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={sceneDurations["intro"]}>
          <SceneIntro audioSrc={audioSrcs["intro"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["concepto"]}>
          <SceneConcepto audioSrc={audioSrcs["concepto"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["dashboard"]}>
          <SceneDashboard audioSrc={audioSrcs["dashboard"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["crear-ingresos"]}>
          <SceneCrearIngresos audioSrc={audioSrcs["crear-ingresos"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["crear-gastos"]}>
          <SceneCrearGastos audioSrc={audioSrcs["crear-gastos"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["aprobar"]}>
          <SceneAprobar audioSrc={audioSrcs["aprobar"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["desaprobar"]}>
          <SceneDesaprobar audioSrc={audioSrcs["desaprobar"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["exportar"]}>
          <SceneExportar audioSrc={audioSrcs["exportar"]} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={TIMING} />
        <TransitionSeries.Sequence durationInFrames={sceneDurations["cierre"]}>
          <SceneCierre audioSrc={audioSrcs["cierre"]} />
        </TransitionSeries.Sequence>
      </TransitionSeries>
    </AbsoluteFill>
  );
}
