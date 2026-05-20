import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
  Easing,
  staticFile,
  Sequence,
  CalculateMetadataFunction,
} from "remotion";
import { Audio } from "@remotion/media";
import { TransitionSeries, linearTiming, springTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";

// ── Constantes ─────────────────────────────────────────────────────────────
export const VIDEO_FPS = 30;
const TRANSITION_FRAMES = 18;
const AUDIO_DELAY_FRAMES = 15; // 0.5s pausa antes de narración

// ── Tipos ───────────────────────────────────────────────────────────────────
type SceneDurations = {
  intro: number; concepto: number; estados: number; dashboard: number;
  crearBasico: number; crearValores: number; aprobar: number; anular: number; cierre: number;
};
type AudioSrcs = Partial<Record<keyof SceneDurations, string>>;
export type VideoProps = { sceneDurations: SceneDurations; audioSrcs: AudioSrcs };

// Duraciones por defecto (frames @ 30fps) — se sobreescriben con audio real
export const DEFAULT_SCENE_DURATIONS: SceneDurations = {
  intro:        120,  // 4s
  concepto:     330,  // 11s
  estados:      360,  // 12s
  dashboard:    270,  // 9s
  crearBasico:  330,  // 11s
  crearValores: 330,  // 11s
  aprobar:      270,  // 9s
  anular:       270,  // 9s
  cierre:       180,  // 6s
};

export const VIDEO_DURATION_FRAMES =
  Object.values(DEFAULT_SCENE_DURATIONS).reduce((a, b) => a + b, 0) - 8 * TRANSITION_FRAMES;

// ── calculateMetadata ───────────────────────────────────────────────────────
const AUDIO_IDS = ['intro','concepto','estados','dashboard','crear-basico','crear-valores','aprobar','anular','cierre'];
const DURATION_KEYS: (keyof SceneDurations)[] = ['intro','concepto','estados','dashboard','crearBasico','crearValores','aprobar','anular','cierre'];

export const calculateMetadata: CalculateMetadataFunction<VideoProps> = async () => {
  const durations = { ...DEFAULT_SCENE_DURATIONS };
  const audioSrcs: AudioSrcs = {};

  try {
    const resp = await fetch(staticFile('voiceover/durations.json'));
    if (resp.ok) {
      const json: Record<string, number> = await resp.json();
      AUDIO_IDS.forEach((id, i) => {
        if (json[id]) durations[DURATION_KEYS[i]] = Math.ceil(json[id] * VIDEO_FPS) + AUDIO_DELAY_FRAMES + 20;
      });
    }
  } catch { /* usar defaults */ }

  // Solo incluir audioSrc si el archivo existe (evita crash en render)
  await Promise.all(AUDIO_IDS.map(async (id, i) => {
    try {
      const r = await fetch(staticFile(`voiceover/${id}.wav`));
      if (r.ok) audioSrcs[DURATION_KEYS[i]] = `voiceover/${id}.wav`;
    } catch { /* archivo no disponible */ }
  }));

  const totalFrames = Object.values(durations).reduce((a, b) => a + b, 0) - 8 * TRANSITION_FRAMES;
  return { durationInFrames: totalFrames, props: { sceneDurations: durations, audioSrcs } };
};

// ── Paleta de colores Gesprecon ─────────────────────────────────────────────
const C = {
  bg:       "#0D1117",
  bgCard:   "#161B22",
  bgInset:  "#1C2128",
  border:   "#30363D",
  yellow:   "#FFD600",
  blue:     "#3B82F6",
  green:    "#4ADE80",
  red:      "#EF4444",
  purple:   "#A78BFA",
  cyan:     "#38BDF8",
  text:     "#E6EDF3",
  textMut:  "#8B949E",
} as const;

// ── Helpers de animación ────────────────────────────────────────────────────
function useFadeIn(delayFrames = 0, durationFrames = 20) {
  const frame = useCurrentFrame();
  return interpolate(frame, [delayFrames, delayFrames + durationFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.quad),
  });
}

function useSlideUp(delayFrames = 0, durationFrames = 25) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progress = spring({ frame: frame - delayFrames, fps, config: { damping: 200 }, durationInFrames: durationFrames });
  return interpolate(progress, [0, 1], [40, 0]);
}

function useSpring(delayFrames = 0) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delayFrames, fps, config: { damping: 20, stiffness: 200 } });
}

// ── Componentes reutilizables ───────────────────────────────────────────────

const Background: React.FC<{ children?: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ backgroundColor: C.bg, fontFamily: "monospace" }}>
    {/* Grid de fondo sutil */}
    <div style={{
      position: "absolute", inset: 0,
      backgroundImage: `linear-gradient(${C.border}22 1px, transparent 1px), linear-gradient(90deg, ${C.border}22 1px, transparent 1px)`,
      backgroundSize: "40px 40px",
    }} />
    {children}
  </AbsoluteFill>
);

const Tag: React.FC<{ text: string; color?: string }> = ({ text, color = C.blue }) => (
  <span style={{
    fontFamily: "monospace", fontSize: 11, fontWeight: 700,
    letterSpacing: 2, color, border: `1px solid ${color}44`,
    padding: "3px 10px", borderRadius: 3,
  }}>
    {text}
  </span>
);

const Divider: React.FC<{ color?: string; opacity?: number }> = ({ color = C.yellow, opacity = 0.6 }) => (
  <div style={{ width: 48, height: 3, backgroundColor: color, opacity, borderRadius: 2, margin: "12px 0" }} />
);

const Card: React.FC<{
  children: React.ReactNode;
  borderColor?: string;
  style?: React.CSSProperties;
}> = ({ children, borderColor = C.border, style }) => (
  <div style={{
    backgroundColor: C.bgCard,
    border: `1px solid ${borderColor}`,
    borderRadius: 8,
    padding: "20px 24px",
    ...style,
  }}>
    {children}
  </div>
);

const StepBadge: React.FC<{ n: number; color: string }> = ({ n, color }) => (
  <div style={{
    width: 32, height: 32, borderRadius: "50%",
    backgroundColor: color + "22", border: `2px solid ${color}`,
    display: "flex", alignItems: "center", justifyContent: "center",
    fontFamily: "monospace", fontWeight: 700, fontSize: 14, color,
    flexShrink: 0,
  }}>
    {n}
  </div>
);

// ── ESCENA 1: Intro ─────────────────────────────────────────────────────────
const SceneIntro: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const titleOpacity = useFadeIn(5, 25);
  const titleY = useSlideUp(5, 25);
  const subtitleOpacity = useFadeIn(20, 20);
  const tagOpacity = useFadeIn(35, 20);
  const lineScale = useSpring(10);

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16 }}>
        {/* Código sistema */}
        <div style={{ opacity: tagOpacity, display: "flex", gap: 12 }}>
          <Tag text="GESPRECON" color={C.yellow} />
          <Tag text="MÓDULO PRESUPUESTAL" color={C.blue} />
        </div>

        {/* Línea decorativa */}
        <div style={{
          width: interpolate(lineScale, [0, 1], [0, 200]),
          height: 2,
          background: `linear-gradient(90deg, ${C.yellow}, ${C.blue})`,
          borderRadius: 2,
        }} />

        {/* Título principal */}
        <div style={{ opacity: titleOpacity, transform: `translateY(${titleY}px)`, textAlign: "center" }}>
          <h1 style={{
            color: C.text, fontSize: 62, fontWeight: 900,
            fontFamily: "monospace", letterSpacing: 6,
            margin: 0, lineHeight: 1.1,
          }}>
            VIGENCIAS
          </h1>
          <h1 style={{
            color: C.yellow, fontSize: 62, fontWeight: 900,
            fontFamily: "monospace", letterSpacing: 6,
            margin: 0, lineHeight: 1.1,
          }}>
            FUTURAS
          </h1>
        </div>

        {/* Subtítulo */}
        <div style={{ opacity: subtitleOpacity, textAlign: "center", marginTop: 8 }}>
          <p style={{ color: C.textMut, fontSize: 18, fontFamily: "monospace", letterSpacing: 3, margin: 0 }}>
            PRESUPUESTALES
          </p>
          <p style={{ color: C.textMut, fontSize: 13, fontFamily: "monospace", letterSpacing: 1.5, margin: "8px 0 0" }}>
            LEY 819/2003 · DECRETO 111/1996
          </p>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 2: ¿Qué son? ─────────────────────────────────────────────────────
const SceneConcepto: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const titleOp = useFadeIn(5, 20);
  const leftOp  = useFadeIn(20, 25);
  const rightOp = useFadeIn(40, 25);
  const exOp    = useFadeIn(65, 25);

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "50px 80px", display: "flex", flexDirection: "column", gap: 28 }}>
        {/* Header */}
        <div style={{ opacity: titleOp }}>
          <Tag text="¿QUÉ SON?" color={C.cyan} />
          <h2 style={{ color: C.text, fontSize: 36, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 3 }}>
            AUTORIZACIONES DE COMPROMISOS MULTI-ANUALES
          </h2>
          <Divider color={C.cyan} />
        </div>

        {/* Dos columnas */}
        <div style={{ display: "flex", gap: 24, flex: 1 }}>
          {/* Columna izquierda */}
          <Card borderColor={C.blue + "88"} style={{ flex: 1, opacity: leftOp }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{ width: 8, height: 8, borderRadius: "50%", backgroundColor: C.blue }} />
                <span style={{ color: C.blue, fontFamily: "monospace", fontSize: 12, fontWeight: 700, letterSpacing: 2 }}>
                  DEFINICIÓN
                </span>
              </div>
              <p style={{ color: C.text, fontSize: 16, lineHeight: 1.7, margin: 0, fontFamily: "sans-serif" }}>
                Permiten <strong style={{ color: C.yellow }}>comprometer presupuesto de años futuros</strong> dentro
                del año fiscal en curso. El gasto se aprueba hoy, pero se ejecuta en vigencias siguientes.
              </p>
              <div style={{ borderTop: `1px solid ${C.border}`, paddingTop: 14 }}>
                <p style={{ color: C.textMut, fontSize: 14, lineHeight: 1.7, margin: 0, fontFamily: "monospace" }}>
                  ⚖️ Obligación legal: mínimo <span style={{ color: C.green }}>15% del valor total</span> debe
                  comprometerse en la vigencia actual (Art. 10, Ley 819/2003).
                </p>
              </div>
            </div>
          </Card>

          {/* Columna derecha */}
          <Card borderColor={C.green + "88"} style={{ flex: 1, opacity: rightOp }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{ width: 8, height: 8, borderRadius: "50%", backgroundColor: C.green }} />
                <span style={{ color: C.green, fontFamily: "monospace", fontSize: 12, fontWeight: 700, letterSpacing: 2 }}>
                  TIPOS
                </span>
              </div>
              {[
                { tipo: "ORDINARIA", desc: "No excede el período de gobierno. Aprueba el CONFIS.", color: C.blue },
                { tipo: "EXCEPCIONAL", desc: "Excede el período de gobierno. Requiere aprobación de Concejo, Asamblea o Junta Directiva.", color: C.purple },
              ].map(({ tipo, desc, color }) => (
                <div key={tipo} style={{ backgroundColor: C.bgInset, borderRadius: 6, padding: "12px 16px", borderLeft: `3px solid ${color}` }}>
                  <p style={{ color, fontFamily: "monospace", fontSize: 12, fontWeight: 700, margin: "0 0 4px", letterSpacing: 1 }}>{tipo}</p>
                  <p style={{ color: C.textMut, fontSize: 13, margin: 0, fontFamily: "sans-serif", lineHeight: 1.5 }}>{desc}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Ejemplo rápido */}
        <div style={{
          opacity: exOp,
          backgroundColor: C.yellow + "11",
          border: `1px solid ${C.yellow}44`,
          borderRadius: 6, padding: "12px 20px",
          display: "flex", alignItems: "center", gap: 16,
        }}>
          <span style={{ fontSize: 22 }}>💡</span>
          <p style={{ color: C.textMut, fontSize: 14, margin: 0, fontFamily: "sans-serif", lineHeight: 1.5 }}>
            <strong style={{ color: C.yellow }}>Ejemplo:</strong> En 2025, se firma un contrato de obra de $300M a 3 años.
            Se comprometen $90M en 2025 (30%) + $105M en 2026 + $105M en 2027 → requiere <strong style={{ color: C.text }}>Vigencia Futura</strong>.
          </p>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 3: Flujo de Estados ──────────────────────────────────────────────
const SceneEstados: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const ESTADOS = [
    { label: "SOLICITADA", color: C.cyan,   desc: "Solicitud registrada, pendiente de aprobación" },
    { label: "APROBADA",   color: C.green,  desc: "Acto administrativo emitido" },
    { label: "COMPROMETIDA", color: C.blue, desc: "RP expedido y vinculado" },
    { label: "EJECUTADA",  color: C.purple, desc: "Gasto efectivamente ejecutado" },
  ];
  const LATERALES = [
    { label: "CADUCADA",  color: C.yellow, desc: "Sin RP al 31 dic", from: 1 },
    { label: "ANULADA",   color: C.red,    desc: "Cancelada con justificación", from: 0 },
  ];

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "48px 80px", display: "flex", flexDirection: "column", gap: 24 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Tag text="CICLO DE VIDA" color={C.purple} />
          <h2 style={{ color: C.text, fontSize: 36, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 3 }}>
            FLUJO DE ESTADOS
          </h2>
          <Divider color={C.purple} />
        </div>

        {/* Flujo principal */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 0, flex: 1, marginTop: 16 }}>
          {ESTADOS.map((est, i) => {
            const delay = 15 + i * 22;
            const scale = spring({ frame: frame - delay, fps, config: { damping: 20, stiffness: 200 } });
            const arrowOp = useFadeIn(delay + 20, 15);

            return (
              <React.Fragment key={est.label}>
                {/* Estado */}
                <div style={{
                  transform: `scale(${scale})`,
                  display: "flex", flexDirection: "column", alignItems: "center", gap: 10,
                  width: 160,
                }}>
                  <div style={{
                    backgroundColor: est.color + "22",
                    border: `2px solid ${est.color}`,
                    borderRadius: 8, padding: "14px 16px",
                    textAlign: "center", width: "100%",
                  }}>
                    <p style={{ color: est.color, fontFamily: "monospace", fontSize: 12, fontWeight: 700, margin: 0, letterSpacing: 1 }}>
                      {est.label}
                    </p>
                  </div>
                  <p style={{ color: C.textMut, fontSize: 11, textAlign: "center", margin: 0, fontFamily: "sans-serif", lineHeight: 1.4, maxWidth: 140 }}>
                    {est.desc}
                  </p>
                </div>

                {/* Flecha */}
                {i < ESTADOS.length - 1 && (
                  <div style={{ opacity: arrowOp, display: "flex", alignItems: "center", marginBottom: 28 }}>
                    <div style={{ width: 32, height: 2, backgroundColor: C.textMut }} />
                    <div style={{ width: 0, height: 0, borderTop: "6px solid transparent", borderBottom: "6px solid transparent", borderLeft: `8px solid ${C.textMut}` }} />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>

        {/* Estados laterales */}
        <div style={{ display: "flex", gap: 16, justifyContent: "center" }}>
          {LATERALES.map((lat, i) => {
            const op = useFadeIn(90 + i * 20, 20);
            return (
              <div key={lat.label} style={{
                opacity: op,
                backgroundColor: lat.color + "11",
                border: `1px dashed ${lat.color}88`,
                borderRadius: 6, padding: "10px 20px",
                display: "flex", alignItems: "center", gap: 12,
              }}>
                <span style={{ color: lat.color, fontFamily: "monospace", fontSize: 12, fontWeight: 700 }}>
                  {lat.label}
                </span>
                <span style={{ color: C.textMut, fontSize: 12, fontFamily: "sans-serif" }}>
                  — {lat.desc}
                </span>
              </div>
            );
          })}
        </div>

        {/* Nota caducidad */}
        <div style={{
          opacity: useFadeIn(130, 20),
          backgroundColor: C.bgInset, borderRadius: 6, padding: "10px 18px",
          border: `1px solid ${C.border}`,
          display: "flex", alignItems: "center", gap: 10,
        }}>
          <span style={{ fontSize: 16 }}>⏰</span>
          <p style={{ color: C.textMut, fontSize: 13, margin: 0, fontFamily: "monospace" }}>
            Caducidad automática: si al <strong style={{ color: C.yellow }}>31 de diciembre</strong> no se ha expedido
            un RP vinculado, el sistema pasa el estado a <strong style={{ color: C.yellow }}>CADUCADA</strong> automáticamente.
          </p>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 4: Dashboard / Página principal ──────────────────────────────────
const SceneDashboard: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const KPIs = [
    { label: "Total Autorizaciones", value: "12", color: "#6366F1", icon: "📋" },
    { label: "Valor Total",          value: "$1.240M", color: C.green,  icon: "💰" },
    { label: "Ordinarias",           value: "8",    color: C.blue,   icon: "📄" },
    { label: "Excepcionales",        value: "4",    color: C.purple, icon: "⚡" },
  ];

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "48px 80px", display: "flex", flexDirection: "column", gap: 24 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Tag text="PÁGINA PRINCIPAL" color={C.blue} />
          <h2 style={{ color: C.text, fontSize: 36, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 3 }}>
            RESUMEN Y LISTADO
          </h2>
          <Divider color={C.blue} />
        </div>

        {/* KPI Cards */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
          {KPIs.map((kpi, i) => {
            const scale = spring({ frame: frame - (15 + i * 18), fps, config: { damping: 20, stiffness: 200 } });
            return (
              <div key={kpi.label} style={{ transform: `scale(${scale})` }}>
                <Card borderColor={kpi.color + "55"} style={{ display: "flex", alignItems: "center", gap: 14 }}>
                  <span style={{ fontSize: 28 }}>{kpi.icon}</span>
                  <div>
                    <p style={{ color: C.textMut, fontSize: 12, fontFamily: "monospace", margin: "0 0 4px", letterSpacing: 1 }}>
                      {kpi.label.toUpperCase()}
                    </p>
                    <p style={{ color: kpi.color, fontSize: 26, fontWeight: 700, fontFamily: "monospace", margin: 0 }}>
                      {kpi.value}
                    </p>
                  </div>
                </Card>
              </div>
            );
          })}
        </div>

        {/* Barra de filtros */}
        <div style={{ opacity: useFadeIn(75, 20) }}>
          <Card borderColor={C.border}>
            <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
              <div style={{
                flex: 1, backgroundColor: C.bgInset, border: `1px solid ${C.border}`,
                borderRadius: 6, padding: "10px 14px", display: "flex", alignItems: "center", gap: 8,
              }}>
                <span style={{ color: C.textMut, fontSize: 14 }}>🔍</span>
                <span style={{ color: C.textMut, fontSize: 14, fontFamily: "monospace" }}>Buscar por número, objeto...</span>
              </div>
              {["Tipo ▾", "Estado ▾"].map(label => (
                <div key={label} style={{
                  backgroundColor: C.bgInset, border: `1px solid ${C.border}`,
                  borderRadius: 6, padding: "10px 16px",
                  color: C.textMut, fontSize: 13, fontFamily: "monospace",
                }}>
                  {label}
                </div>
              ))}
              <div style={{
                backgroundColor: C.blue + "22", border: `1px solid ${C.blue}`,
                borderRadius: 6, padding: "10px 18px",
                color: C.blue, fontSize: 13, fontFamily: "monospace", fontWeight: 700,
              }}>
                Filtrar
              </div>
              <div style={{
                backgroundColor: C.green + "22", border: `1px solid ${C.green}`,
                borderRadius: 6, padding: "10px 18px",
                color: C.green, fontSize: 13, fontFamily: "monospace", fontWeight: 700,
              }}>
                + Nueva VF
              </div>
            </div>
          </Card>
        </div>

        {/* Tabla mock */}
        <div style={{ opacity: useFadeIn(95, 20) }}>
          <Card>
            {/* Cabecera tabla */}
            <div style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr 1fr 1fr 1fr",
              gap: 8, borderBottom: `1px solid ${C.border}`, paddingBottom: 10, marginBottom: 10,
            }}>
              {["Número", "Tipo", "Estado", "Valor Total", "Acciones"].map(col => (
                <span key={col} style={{ color: C.textMut, fontSize: 11, fontFamily: "monospace", fontWeight: 700, letterSpacing: 1 }}>
                  {col.toUpperCase()}
                </span>
              ))}
            </div>
            {/* Fila de ejemplo */}
            {[
              ["VF-2025-0001", "Ordinaria", "APROBADA", "$120.000.000", ""],
              ["VF-2025-0002", "Excepcional", "SOLICITADA", "$450.000.000", ""],
            ].map((row, i) => (
              <div key={i} style={{
                display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr 1fr",
                gap: 8, padding: "8px 0", borderBottom: `1px solid ${C.border}22`,
              }}>
                <span style={{ color: C.blue, fontFamily: "monospace", fontSize: 13 }}>{row[0]}</span>
                <span style={{ color: C.text, fontFamily: "sans-serif", fontSize: 13 }}>{row[1]}</span>
                <span style={{
                  color: row[2] === "APROBADA" ? C.green : C.cyan,
                  fontFamily: "monospace", fontSize: 12, fontWeight: 700,
                }}>
                  {row[2]}
                </span>
                <span style={{ color: C.text, fontFamily: "monospace", fontSize: 13 }}>{row[3]}</span>
                <div style={{ display: "flex", gap: 6 }}>
                  {["👁️", "✅", "🚫"].map(icon => (
                    <span key={icon} style={{
                      backgroundColor: C.bgInset, borderRadius: 4, padding: "2px 6px", fontSize: 12,
                    }}>{icon}</span>
                  ))}
                </div>
              </div>
            ))}
          </Card>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 5: Crear VF — Campos básicos ─────────────────────────────────────
const SceneCrearBasico: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const CAMPOS = [
    { label: "Tipo",               value: "ORDINARIA",                        color: C.blue,   delay: 20, required: true },
    { label: "Organismo Aprobador",value: "CONFIS",                           color: C.purple, delay: 40, required: true },
    { label: "Vigencia Fiscal",    value: "2025",                             color: C.cyan,   delay: 60, required: true },
    { label: "Rubro Presupuestal", value: "2-2-01-01 — Contratos de Obra",   color: C.green,  delay: 80, required: true },
    { label: "Objeto",             value: "Construcción sede administrativa", color: C.text,   delay: 100, required: true },
    { label: "Justificación",      value: "Necesidad técnica según estudio previo...", color: C.text, delay: 120, required: true },
  ];

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "48px 80px", display: "flex", flexDirection: "column", gap: 20 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Tag text="NUEVA VIGENCIA FUTURA" color={C.green} />
          <h2 style={{ color: C.text, fontSize: 34, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 2 }}>
            CAMPOS OBLIGATORIOS
          </h2>
          <Divider color={C.green} />
        </div>

        {/* Campos */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, flex: 1 }}>
          {CAMPOS.map((campo, i) => {
            const opacity = interpolate(frame, [campo.delay, campo.delay + 20], [0, 1], {
              extrapolateLeft: "clamp", extrapolateRight: "clamp",
            });
            const y = interpolate(frame, [campo.delay, campo.delay + 20], [20, 0], {
              extrapolateLeft: "clamp", extrapolateRight: "clamp",
              easing: Easing.out(Easing.quad),
            });

            return (
              <div key={campo.label} style={{ opacity, transform: `translateY(${y}px)` }}>
                <div style={{ marginBottom: 4, display: "flex", alignItems: "center", gap: 6 }}>
                  <span style={{ color: campo.required ? C.red : C.textMut, fontFamily: "monospace", fontSize: 10 }}>
                    {campo.required ? "* " : ""}
                  </span>
                  <span style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1 }}>
                    {campo.label.toUpperCase()}
                  </span>
                </div>
                <div style={{
                  backgroundColor: C.bgInset, border: `1px solid ${campo.color}55`,
                  borderRadius: 6, padding: "10px 14px",
                  borderLeft: `3px solid ${campo.color}`,
                }}>
                  <span style={{ color: campo.color, fontFamily: campo.label === "Tipo" || campo.label === "Organismo Aprobador" ? "monospace" : "sans-serif", fontSize: 14 }}>
                    {campo.value}
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {/* Regla CONFIS */}
        <div style={{
          opacity: useFadeIn(140, 20),
          backgroundColor: C.purple + "11", border: `1px solid ${C.purple}44`,
          borderRadius: 6, padding: "10px 18px",
          display: "flex", alignItems: "center", gap: 10,
        }}>
          <span style={{ fontSize: 16 }}>📋</span>
          <p style={{ color: C.textMut, fontSize: 13, margin: 0, fontFamily: "monospace" }}>
            <strong style={{ color: C.purple }}>Regla:</strong> VF Ordinaria → solo CONFIS. VF Excepcional → Concejo, Asamblea o Junta Directiva.
          </p>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 6: Crear VF — Valores y detalles ─────────────────────────────────
const SceneCrearValores: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const DETALLES = [
    { anio: 2026, valor: "$105.000.000", pct: "35%" },
    { anio: 2027, valor: "$105.000.000", pct: "35%" },
  ];

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "48px 80px", display: "flex", flexDirection: "column", gap: 22 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Tag text="NUEVA VIGENCIA FUTURA" color={C.green} />
          <h2 style={{ color: C.text, fontSize: 34, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 2 }}>
            VALORES Y DISTRIBUCIÓN POR AÑO
          </h2>
          <Divider color={C.green} />
        </div>

        <div style={{ display: "flex", gap: 24, flex: 1 }}>
          {/* Columna izquierda: valores */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 16 }}>
            {/* Valor total */}
            <div style={{ opacity: useFadeIn(15, 20) }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1, margin: "0 0 6px" }}>
                * VALOR TOTAL
              </p>
              <div style={{ backgroundColor: C.bgInset, border: `2px solid ${C.yellow}`, borderRadius: 6, padding: "14px 18px" }}>
                <span style={{ color: C.yellow, fontFamily: "monospace", fontSize: 22, fontWeight: 700 }}>
                  $300.000.000
                </span>
                <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, margin: "4px 0 0" }}>
                  Vigencia actual + todos los años futuros
                </p>
              </div>
            </div>

            {/* Valor vigencia actual */}
            <div style={{ opacity: useFadeIn(35, 20) }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1, margin: "0 0 6px" }}>
                * VALOR VIGENCIA ACTUAL (MÍN. 15%)
              </p>
              <div style={{ backgroundColor: C.bgInset, border: `2px solid ${C.green}`, borderRadius: 6, padding: "14px 18px" }}>
                <span style={{ color: C.green, fontFamily: "monospace", fontSize: 22, fontWeight: 700 }}>
                  $90.000.000
                </span>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 6 }}>
                  {/* Barra de progreso */}
                  <div style={{ flex: 1, height: 4, backgroundColor: C.border, borderRadius: 2 }}>
                    <div style={{
                      width: `${interpolate(frame, [50, 80], [0, 30], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}%`,
                      height: "100%", backgroundColor: C.green, borderRadius: 2,
                    }} />
                  </div>
                  <span style={{ color: C.green, fontFamily: "monospace", fontSize: 12, fontWeight: 700 }}>30%</span>
                  <span style={{ color: C.textMut, fontSize: 11 }}>≥ 15% ✓</span>
                </div>
              </div>
            </div>
          </div>

          {/* Columna derecha: detalles por año */}
          <div style={{ flex: 1, opacity: useFadeIn(60, 20) }}>
            <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1, margin: "0 0 10px" }}>
              * DETALLES POR AÑO FUTURO
            </p>
            <Card borderColor={C.border}>
              {/* Header */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 80px", gap: 8, borderBottom: `1px solid ${C.border}`, paddingBottom: 8, marginBottom: 8 }}>
                {["AÑO", "VALOR", "%"].map(h => (
                  <span key={h} style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700 }}>{h}</span>
                ))}
              </div>

              {DETALLES.map((d, i) => {
                const rowOp = interpolate(frame, [75 + i * 20, 95 + i * 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
                return (
                  <div key={d.anio} style={{
                    opacity: rowOp,
                    display: "grid", gridTemplateColumns: "1fr 1fr 80px",
                    gap: 8, padding: "10px 0", borderBottom: `1px solid ${C.border}33`,
                    alignItems: "center",
                  }}>
                    <span style={{ color: C.blue, fontFamily: "monospace", fontSize: 16, fontWeight: 700 }}>{d.anio}</span>
                    <span style={{ color: C.text, fontFamily: "monospace", fontSize: 14 }}>{d.valor}</span>
                    <span style={{ color: C.textMut, fontFamily: "monospace", fontSize: 13 }}>{d.pct}</span>
                  </div>
                );
              })}

              {/* Botón agregar año */}
              <div style={{
                opacity: useFadeIn(115, 20),
                marginTop: 10, border: `1px dashed ${C.blue}66`,
                borderRadius: 4, padding: "8px 0", textAlign: "center",
                color: C.blue, fontFamily: "monospace", fontSize: 13,
              }}>
                + Agregar otro año
              </div>
            </Card>
          </div>
        </div>

        {/* Suma = valor total */}
        <div style={{
          opacity: useFadeIn(140, 20),
          backgroundColor: C.green + "11", border: `1px solid ${C.green}44`,
          borderRadius: 6, padding: "12px 20px",
          display: "flex", justifyContent: "space-between", alignItems: "center",
        }}>
          <span style={{ color: C.textMut, fontFamily: "monospace", fontSize: 13 }}>
            Vigencia actual ($90M) + Año 2026 ($105M) + Año 2027 ($105M)
          </span>
          <span style={{ color: C.green, fontFamily: "monospace", fontSize: 15, fontWeight: 700 }}>
            = $300.000.000 ✓
          </span>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 7: Aprobar ────────────────────────────────────────────────────────
const SceneAprobar: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const arrowProgress = spring({ frame: frame - 80, fps, config: { damping: 200 }, durationInFrames: 30 });

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "48px 80px", display: "flex", flexDirection: "column", gap: 24 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Tag text="ACCIÓN" color={C.green} />
          <h2 style={{ color: C.text, fontSize: 36, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 3 }}>
            APROBAR VIGENCIA FUTURA
          </h2>
          <Divider color={C.green} />
        </div>

        <div style={{ display: "flex", gap: 28, flex: 1 }}>
          {/* Formulario de aprobación */}
          <div style={{ flex: 1, opacity: useFadeIn(20, 25), display: "flex", flexDirection: "column", gap: 16 }}>
            <p style={{ color: C.textMut, fontSize: 14, fontFamily: "sans-serif", lineHeight: 1.6, margin: 0 }}>
              Para aprobar, se requiere el <strong style={{ color: C.text }}>número del acto administrativo</strong> (resolución,
              acuerdo o acta) emitido por el organismo aprobador correspondiente.
            </p>

            <div>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1, margin: "0 0 6px" }}>
                * NÚMERO ACTO DE APROBACIÓN
              </p>
              <div style={{ backgroundColor: C.bgInset, border: `2px solid ${C.green}`, borderRadius: 6, padding: "12px 16px" }}>
                <span style={{ color: C.green, fontFamily: "monospace", fontSize: 15 }}>
                  CONFIS-2025-047
                </span>
              </div>
            </div>

            <div>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1, margin: "0 0 6px" }}>
                OBSERVACIONES (OPCIONAL)
              </p>
              <div style={{ backgroundColor: C.bgInset, border: `1px solid ${C.border}`, borderRadius: 6, padding: "12px 16px", minHeight: 60 }}>
                <span style={{ color: C.textMut, fontFamily: "sans-serif", fontSize: 14 }}>
                  Aprobada en sesión del CONFIS del 15 de enero de 2025...
                </span>
              </div>
            </div>

            {/* Botón */}
            <div style={{ opacity: useFadeIn(70, 20) }}>
              <div style={{
                backgroundColor: C.green, borderRadius: 6, padding: "14px 24px",
                display: "inline-flex", alignItems: "center", gap: 10,
              }}>
                <span style={{ fontSize: 16 }}>✅</span>
                <span style={{ color: "#0D1117", fontFamily: "monospace", fontSize: 14, fontWeight: 700, letterSpacing: 1 }}>
                  APROBAR VIGENCIA FUTURA
                </span>
              </div>
            </div>
          </div>

          {/* Cambio de estado */}
          <div style={{ width: 220, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16 }}>
            {/* Estado origen */}
            <div style={{
              opacity: useFadeIn(15, 20),
              backgroundColor: C.cyan + "22", border: `2px solid ${C.cyan}`,
              borderRadius: 8, padding: "14px 20px", textAlign: "center", width: "100%",
            }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 10, margin: "0 0 4px" }}>ESTADO ACTUAL</p>
              <p style={{ color: C.cyan, fontFamily: "monospace", fontSize: 14, fontWeight: 700, margin: 0 }}>SOLICITADA</p>
            </div>

            {/* Flecha animada */}
            <div style={{
              opacity: arrowProgress,
              transform: `translateY(${interpolate(arrowProgress, [0, 1], [-10, 0])}px)`,
              display: "flex", flexDirection: "column", alignItems: "center", gap: 2,
            }}>
              <div style={{ width: 2, height: 30, backgroundColor: C.green }} />
              <div style={{ width: 0, height: 0, borderLeft: "8px solid transparent", borderRight: "8px solid transparent", borderTop: `10px solid ${C.green}` }} />
            </div>

            {/* Estado destino */}
            <div style={{
              opacity: arrowProgress,
              transform: `scale(${interpolate(arrowProgress, [0, 1], [0.8, 1])})`,
              backgroundColor: C.green + "22", border: `2px solid ${C.green}`,
              borderRadius: 8, padding: "14px 20px", textAlign: "center", width: "100%",
            }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 10, margin: "0 0 4px" }}>NUEVO ESTADO</p>
              <p style={{ color: C.green, fontFamily: "monospace", fontSize: 14, fontWeight: 700, margin: 0 }}>APROBADA</p>
            </div>
          </div>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 8: Anular ─────────────────────────────────────────────────────────
const SceneAnular: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const arrowProgress = spring({ frame: frame - 65, fps, config: { damping: 200 }, durationInFrames: 25 });

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ padding: "48px 80px", display: "flex", flexDirection: "column", gap: 24 }}>
        {/* Header */}
        <div style={{ opacity: useFadeIn(0, 20) }}>
          <Tag text="ACCIÓN" color={C.red} />
          <h2 style={{ color: C.text, fontSize: 36, fontFamily: "monospace", fontWeight: 700, margin: "10px 0 0", letterSpacing: 3 }}>
            ANULAR VIGENCIA FUTURA
          </h2>
          <Divider color={C.red} />
        </div>

        {/* Advertencia */}
        <div style={{
          opacity: useFadeIn(15, 20),
          backgroundColor: C.red + "11", border: `1px solid ${C.red}66`,
          borderRadius: 6, padding: "12px 20px",
          display: "flex", alignItems: "center", gap: 12,
        }}>
          <span style={{ fontSize: 22 }}>⚠️</span>
          <div>
            <p style={{ color: C.red, fontFamily: "monospace", fontSize: 13, fontWeight: 700, margin: "0 0 2px" }}>
              ACCIÓN IRREVERSIBLE
            </p>
            <p style={{ color: C.textMut, fontSize: 13, margin: 0, fontFamily: "sans-serif" }}>
              Solo se puede anular en estado SOLICITADA o APROBADA. Una vez anulada, no se puede revertir.
            </p>
          </div>
        </div>

        <div style={{ display: "flex", gap: 28, flex: 1 }}>
          {/* Formulario */}
          <div style={{ flex: 1, opacity: useFadeIn(30, 20), display: "flex", flexDirection: "column", gap: 16 }}>
            <div>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, letterSpacing: 1, margin: "0 0 6px" }}>
                * JUSTIFICACIÓN DE ANULACIÓN (mín. 10 caracteres)
              </p>
              <div style={{
                backgroundColor: C.bgInset, border: `2px solid ${C.red}`,
                borderRadius: 6, padding: "14px 16px", minHeight: 90,
              }}>
                <span style={{ color: C.text, fontFamily: "sans-serif", fontSize: 14, lineHeight: 1.6 }}>
                  Se anula por decisión institucional. El contrato fue adjudicado
                  a través de otro rubro presupuestal disponible.
                </span>
              </div>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 10, margin: "4px 0 0" }}>
                ✓ 89 caracteres — cumple requisito mínimo
              </p>
            </div>

            {/* Botón */}
            <div style={{ opacity: useFadeIn(55, 20) }}>
              <div style={{
                backgroundColor: C.red, borderRadius: 6, padding: "14px 24px",
                display: "inline-flex", alignItems: "center", gap: 10,
              }}>
                <span style={{ fontSize: 16 }}>🚫</span>
                <span style={{ color: "white", fontFamily: "monospace", fontSize: 14, fontWeight: 700, letterSpacing: 1 }}>
                  ANULAR VIGENCIA FUTURA
                </span>
              </div>
            </div>

            {/* Datos que se guardan */}
            <div style={{ opacity: useFadeIn(75, 20), backgroundColor: C.bgInset, borderRadius: 6, padding: "12px 16px" }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 11, fontWeight: 700, margin: "0 0 8px" }}>
                SE REGISTRA AUTOMÁTICAMENTE:
              </p>
              {[
                { label: "Anulado por", value: "EDUARDO E. ENRÍQUEZ R." },
                { label: "Fecha anulación", value: "2025-04-19" },
                { label: "Justificación", value: "Queda en el historial del registro" },
              ].map(({ label, value }) => (
                <div key={label} style={{ display: "flex", gap: 8, marginBottom: 4 }}>
                  <span style={{ color: C.textMut, fontFamily: "monospace", fontSize: 12, minWidth: 140 }}>{label}:</span>
                  <span style={{ color: C.text, fontFamily: "monospace", fontSize: 12 }}>{value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Cambio de estado */}
          <div style={{ width: 200, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16 }}>
            <div style={{
              opacity: useFadeIn(10, 20),
              backgroundColor: C.cyan + "22", border: `2px solid ${C.cyan}`,
              borderRadius: 8, padding: "14px 20px", textAlign: "center", width: "100%",
            }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 10, margin: "0 0 4px" }}>ESTADO ACTUAL</p>
              <p style={{ color: C.cyan, fontFamily: "monospace", fontSize: 13, fontWeight: 700, margin: 0 }}>SOLICITADA /<br />APROBADA</p>
            </div>

            <div style={{ opacity: arrowProgress, display: "flex", flexDirection: "column", alignItems: "center", gap: 2 }}>
              <div style={{ width: 2, height: 30, backgroundColor: C.red }} />
              <div style={{ width: 0, height: 0, borderLeft: "8px solid transparent", borderRight: "8px solid transparent", borderTop: `10px solid ${C.red}` }} />
            </div>

            <div style={{
              opacity: arrowProgress,
              transform: `scale(${interpolate(arrowProgress, [0, 1], [0.8, 1])})`,
              backgroundColor: C.red + "22", border: `2px solid ${C.red}`,
              borderRadius: 8, padding: "14px 20px", textAlign: "center", width: "100%",
            }}>
              <p style={{ color: C.textMut, fontFamily: "monospace", fontSize: 10, margin: "0 0 4px" }}>NUEVO ESTADO</p>
              <p style={{ color: C.red, fontFamily: "monospace", fontSize: 14, fontWeight: 700, margin: 0 }}>ANULADA</p>
            </div>
          </div>
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── ESCENA 9: Cierre ─────────────────────────────────────────────────────────
const SceneCierre: React.FC<{ audioSrc?: string }> = ({ audioSrc }) => {
  const logoScale = useSpring(5);
  const titleOp   = useFadeIn(20, 25);
  const itemsOp   = useFadeIn(40, 30);

  return (
    <Background>
      {audioSrc && <Sequence from={AUDIO_DELAY_FRAMES}><Audio src={staticFile(audioSrc)} /></Sequence>}
      <AbsoluteFill style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 20 }}>
        {/* Logo */}
        <div style={{
          transform: `scale(${logoScale})`,
          backgroundColor: C.yellow, width: 64, height: 64,
          display: "flex", alignItems: "center", justifyContent: "center", borderRadius: 8,
        }}>
          <span style={{ fontSize: 32, fontWeight: 900, color: C.bg, fontFamily: "monospace" }}>G</span>
        </div>

        <div style={{ opacity: titleOp, textAlign: "center" }}>
          <h1 style={{ color: C.text, fontSize: 40, fontFamily: "monospace", fontWeight: 700, letterSpacing: 4, margin: 0 }}>
            GESPRECON
          </h1>
          <p style={{ color: C.yellow, fontFamily: "monospace", fontSize: 14, letterSpacing: 3, margin: "8px 0 0" }}>
            MÓDULO PRESUPUESTAL · VIGENCIAS FUTURAS
          </p>
        </div>

        <div style={{ opacity: itemsOp, display: "flex", gap: 12, flexWrap: "wrap", justifyContent: "center" }}>
          {["Ley 819/2003", "Decreto 111/1996", "Vigencias Futuras Ordinarias", "Vigencias Futuras Excepcionales"].map(tag => (
            <Tag key={tag} text={tag} color={C.textMut} />
          ))}
        </div>
      </AbsoluteFill>
    </Background>
  );
};

// ── Composición principal ───────────────────────────────────────────────────
export const VigenciasFuturasVideo: React.FC<VideoProps> = ({ sceneDurations, audioSrcs = {} }) => {
  const D = sceneDurations ?? DEFAULT_SCENE_DURATIONS;
  const T = linearTiming({ durationInFrames: TRANSITION_FRAMES });

  return (
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={D.intro}>
        <SceneIntro audioSrc={audioSrcs.intro} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.concepto}>
        <SceneConcepto audioSrc={audioSrcs.concepto} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({ direction: "from-right" })} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.estados}>
        <SceneEstados audioSrc={audioSrcs.estados} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.dashboard}>
        <SceneDashboard audioSrc={audioSrcs.dashboard} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({ direction: "from-right" })} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.crearBasico}>
        <SceneCrearBasico audioSrc={audioSrcs.crearBasico} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({ direction: "from-right" })} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.crearValores}>
        <SceneCrearValores audioSrc={audioSrcs.crearValores} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.aprobar}>
        <SceneAprobar audioSrc={audioSrcs.aprobar} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({ direction: "from-right" })} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.anular}>
        <SceneAnular audioSrc={audioSrcs.anular} />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={T} />

      <TransitionSeries.Sequence durationInFrames={D.cierre}>
        <SceneCierre audioSrc={audioSrcs.cierre} />
      </TransitionSeries.Sequence>
    </TransitionSeries>
  );
};
