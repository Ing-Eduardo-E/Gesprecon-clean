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
    text: "Bienvenidos al tutorial del módulo de Vigencias Futuras Presupuestales de GESPRECON.",
  },
  {
    id: "concepto",
    text: "Las vigencias futuras permiten comprometer presupuesto de vigencias siguientes dentro del año fiscal en curso. La Ley ochocientos diecinueve de dos mil tres exige que mínimo el quince por ciento del valor total se comprometa en la vigencia actual. Existen dos tipos: ordinarias, que no superan el período de gobierno, y excepcionales, que sí lo superan y requieren aprobación de Concejo, Asamblea o Junta Directiva.",
  },
  {
    id: "estados",
    text: "El ciclo de vida de una vigencia futura comienza en estado Solicitada. Al emitir el acto administrativo, pasa a Aprobada. Al expedir el Registro Presupuestal vinculado, queda Comprometida, y finalmente Ejecutada cuando se realiza el gasto. Puede quedar Caducada si al treinta y uno de diciembre no tiene Registro Presupuestal, o Anulada si se cancela con justificación.",
  },
  {
    id: "dashboard",
    text: "En la página principal encontrará el resumen de sus vigencias futuras: total de autorizaciones, valor total, y distribución por tipo y estado. Utilice los filtros para localizar registros por número, objeto, tipo o estado, y cree nuevas vigencias desde el botón Nueva VF.",
  },
  {
    id: "crear-basico",
    text: "Para crear una vigencia futura, diligencie los campos obligatorios: seleccione el tipo, el organismo aprobador, la vigencia fiscal y el rubro presupuestal. Ingrese el objeto del compromiso y su justificación. Recuerde que las vigencias ordinarias deben tener como organismo aprobador al CONFIS, y las excepcionales al Concejo, Asamblea o Junta Directiva.",
  },
  {
    id: "crear-valores",
    text: "En la sección de valores, ingrese el valor total del compromiso y el valor correspondiente a la vigencia actual, que debe ser mínimo el quince por ciento del total. Luego registre los valores para cada año futuro. La suma de todos los valores más el de la vigencia actual debe ser igual al valor total.",
  },
  {
    id: "aprobar",
    text: "Para aprobar una vigencia futura, ingrese el número del acto administrativo emitido por el organismo aprobador, como una resolución o acuerdo del CONFIS. Puede incluir observaciones adicionales. Al confirmar, el estado cambia automáticamente de Solicitada a Aprobada.",
  },
  {
    id: "anular",
    text: "La anulación es irreversible y solo aplica para vigencias en estado Solicitada o Aprobada. Es obligatorio ingresar una justificación de mínimo diez caracteres. El sistema registra automáticamente el usuario que anuló, la fecha y la justificación como trazabilidad del proceso.",
  },
  {
    id: "cierre",
    text: "Eso es todo sobre el manejo de Vigencias Futuras en GESPRECON. Consulte la documentación del sistema para más información sobre el módulo presupuestal.",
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
      // medir duración del archivo existente (44 bytes = header WAV)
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
