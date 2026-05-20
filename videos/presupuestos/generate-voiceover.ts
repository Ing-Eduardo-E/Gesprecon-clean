import { GoogleGenAI } from "@google/genai";
import { writeFileSync, mkdirSync, existsSync, readFileSync } from "fs";
import { join } from "path";

const GEMINI_API_KEY = process.env.GEMINI_API_KEY;
if (!GEMINI_API_KEY) {
  console.error("Error: variable de entorno GEMINI_API_KEY no definida.");
  process.exit(1);
}

const ai = new GoogleGenAI({ apiKey: GEMINI_API_KEY });

function pcmToWav(pcmData: Buffer, sampleRate = 24000): Buffer {
  const numChannels = 1;
  const bitsPerSample = 16;
  const byteRate = (sampleRate * numChannels * bitsPerSample) / 8;
  const blockAlign = (numChannels * bitsPerSample) / 8;
  const dataSize = pcmData.length;
  const wav = Buffer.alloc(44 + dataSize);

  wav.write("RIFF", 0);
  wav.writeUInt32LE(36 + dataSize, 4);
  wav.write("WAVE", 8);
  wav.write("fmt ", 12);
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(numChannels, 22);
  wav.writeUInt32LE(sampleRate, 24);
  wav.writeUInt32LE(byteRate, 28);
  wav.writeUInt16LE(blockAlign, 32);
  wav.writeUInt16LE(bitsPerSample, 34);
  wav.write("data", 36);
  wav.writeUInt32LE(dataSize, 40);
  pcmData.copy(wav, 44);

  return wav;
}

const SCENES = [
  {
    id: "intro",
    text: "Bienvenidos al tutorial del módulo de Presupuestos de Ingresos y Gastos de GESPRECON.",
  },
  {
    id: "concepto",
    text: "Los rubros presupuestales son las líneas de clasificación del presupuesto de una entidad pública. Cada rubro corresponde a una cuenta del CCPET, el Catálogo de Clasificación Presupuestal de Entidades Territoriales. Los ingresos se clasifican en corrientes, recursos de capital, fondos especiales y transferencias. Los gastos se clasifican en funcionamiento, inversión y servicio de la deuda. El sistema exige que el total de ingresos sea igual al total de gastos para que el presupuesto esté balanceado.",
  },
  {
    id: "dashboard",
    text: "En el panel principal encontrará el resumen de la vigencia fiscal activa: el total de ingresos, el total de gastos, el balance y el estado de aprobación de cada tipo de presupuesto. Desde aquí puede acceder a la gestión de rubros de ingresos o de gastos, aprobar el presupuesto general, exportar a Excel y recalcular saldos en caso de discrepancias.",
  },
  {
    id: "crear-ingresos",
    text: "Para crear rubros de ingresos, seleccione el código CCPET correspondiente, por ejemplo uno punto uno para ingresos corrientes, uno punto dos para recursos de capital, uno punto tres para fondos especiales o uno punto cuatro para transferencias. Ingrese el nombre descriptivo y el valor inicial del rubro. También puede importar rubros desde un archivo CSV con homologación automática al catálogo CCPET.",
  },
  {
    id: "crear-gastos",
    text: "Para crear rubros de gastos, seleccione el tipo: funcionamiento para nómina y servicios generales, inversión para proyectos y obra pública, o servicio de la deuda para capital e intereses. Elija el código CCPET y asigne el valor inicial. Tenga en cuenta que solo los rubros de tipo cuenta final, también llamados hojas, tienen saldo disponible para comprometer mediante CDPs. Los rubros padre acumulan el saldo de sus hijos.",
  },
  {
    id: "aprobar",
    text: "Para aprobar el presupuesto general, el sistema verifica que existan rubros de ingresos, rubros de gastos, y que el total de ingresos sea igual al total de gastos. Al aprobar, ambos presupuestos quedan bloqueados, el módulo de CDPs puede comenzar a comprometer sobre los rubros aprobados, y las proyecciones de ingresos se sincronizan automáticamente. La aprobación requiere el permiso correspondiente.",
  },
  {
    id: "desaprobar",
    text: "La desaprobación permite reabrir el presupuesto para modificaciones. Los ingresos solo se pueden desaprobar si no hay recaudos registrados. Los gastos solo se pueden desaprobar si no hay CDPs certificados ni Registros Presupuestales expedidos. Luego de realizar los cambios necesarios, como agregar nuevas fuentes o ajustar valores, debe volver a aprobar el presupuesto para retomar la ejecución.",
  },
  {
    id: "exportar",
    text: "El sistema ofrece tres opciones de exportación a Excel. Puede exportar los rubros de ingresos o los de gastos de forma individual, con su clasificación CCPET y valor inicial. Cuando ambos presupuestos están aprobados, puede exportar el presupuesto consolidado en un solo archivo con ingresos y gastos, jerarquía completa y sumas acumuladas en las cuentas padre.",
  },
  {
    id: "cierre",
    text: "Eso es todo sobre el módulo de Presupuestos de Ingresos y Gastos en GESPRECON. Recuerde que los rubros aprobados son la base para toda la ejecución presupuestal: CDPs, Registros Presupuestales y pagos.",
  },
];

async function generateAudio(text: string): Promise<Buffer> {
  const response = await ai.models.generateContent({
    model: "gemini-2.5-flash-preview-tts",
    contents: [{ parts: [{ text }] }],
    config: {
      responseModalities: ["AUDIO"],
      speechConfig: {
        voiceConfig: {
          prebuiltVoiceConfig: { voiceName: "Charon" },
        },
      },
    },
  });

  const data =
    response.candidates?.[0]?.content?.parts?.[0]?.inlineData?.data;
  if (!data) throw new Error("No se recibió audio del API");
  return Buffer.from(data, "base64");
}

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function main() {
  const outDir = join(process.cwd(), "public", "voiceover");
  mkdirSync(outDir, { recursive: true });

  const durations: Record<string, number> = {};

  for (const [index, scene] of SCENES.entries()) {
    if (index > 0) {
      console.log("  Esperando 22s (límite free tier: 3 req/min)...");
      await sleep(22000);
    }
    const filePath = join(outDir, `${scene.id}.wav`);
    if (existsSync(filePath)) {
      const existing = readFileSync(filePath);
      const pcmBytes = existing.length - 44;
      durations[scene.id] = pcmBytes / (24000 * 1 * 2);
      console.log(`  ↷ ${scene.id}.wav ya existe — ${durations[scene.id].toFixed(2)}s`);
      continue;
    }
    console.log(`Generando: ${scene.id}...`);
    try {
      const pcm = await generateAudio(scene.text);
      const wav = pcmToWav(pcm);
      writeFileSync(filePath, wav);

      const durationSecs = pcm.length / (24000 * 1 * 2);
      durations[scene.id] = durationSecs;
      console.log(`  ✓ ${scene.id}.wav — ${durationSecs.toFixed(2)}s`);
    } catch (err) {
      console.error(`  ✗ Error en ${scene.id}:`, err);
    }
  }

  writeFileSync(
    join(outDir, "durations.json"),
    JSON.stringify(durations, null, 2)
  );
  console.log("\nAudio generado. Duraciones en public/voiceover/durations.json");
}

main().catch(console.error);
