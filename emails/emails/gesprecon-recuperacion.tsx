import {
  Body,
  Button,
  Container,
  Head,
  Heading,
  Hr,
  Html,
  Img,
  Link,
  Preview,
  Section,
  Text,
} from "@react-email/components";
import * as React from "react";

interface GespreconRecuperacionProps {
  nombreCompleto?: string;
  codigoRecuperacion?: string;
  empresa?: string;
  tiempoExpiracion?: string;
}

export const GespreconRecuperacion = ({
  nombreCompleto = "Usuario Ejemplo",
  codigoRecuperacion = "AB12CD34",
  empresa = "Personería Municipal de Albán",
  tiempoExpiracion = "30 minutos",
}: GespreconRecuperacionProps) => {
  const previewText = "Código de recuperación de contraseña - GESPRECON";

  return (
    <Html>
      <Head />
      <Preview>{previewText}</Preview>
      <Body style={main}>
        <Container style={container}>
          <Section style={logoSection}>
            <Img
              src="https://raw.githubusercontent.com/Ing-Eduardo-E/Gesprecon/master/frontend/src/img/logotipo.png"
              width="80"
              height="80"
              alt="GESPRECON"
              style={logo}
            />
          </Section>

          <Heading style={h1}>🔐 Recuperación de Contraseña</Heading>
          
          <Text style={text}>
            Hola <strong>{nombreCompleto}</strong>,
          </Text>

          <Text style={text}>
            Recibimos una solicitud para restablecer la contraseña de tu cuenta en <strong>GESPRECON</strong>.
            Si no fuiste tú, ignora este mensaje y tu contraseña permanecerá sin cambios.
          </Text>

          <Section style={codeBox}>
            <Text style={codeTitle}>
              🔑 Tu código de verificación
            </Text>
            <Text style={codeDisplay}>
              {codigoRecuperacion}
            </Text>
            <Text style={codeNote}>
              Ingresa este código en la página de recuperación
            </Text>
          </Section>

          <Section style={infoBox}>
            <Text style={infoTitle}>⏰ Información importante:</Text>
            <Text style={infoText}>
              • Este código es válido por {tiempoExpiracion}
            </Text>
            <Text style={infoText}>
              • Solo puede usarse una vez
            </Text>
            <Text style={infoText}>
              • Si no lo solicitaste, ignora este email
            </Text>
            <Text style={infoText}>
              • Tu contraseña actual permanece activa hasta que la cambies
            </Text>
          </Section>

          <Hr style={hr} />

          <Section style={securityBox}>
            <Text style={securityTitle}>🛡️ Recomendaciones de seguridad:</Text>
            <Text style={securityText}>
              ✓ Nunca compartas este código con nadie
            </Text>
            <Text style={securityText}>
              ✓ GESPRECON nunca te pedirá este código por teléfono o email
            </Text>
            <Text style={securityText}>
              ✓ Si recibes solicitudes sospechosas, contacta a soporte
            </Text>
          </Section>

          <Hr style={hr} />

          <Text style={footer}>
            <strong>Empresa:</strong> {empresa}
            <br />
            <strong>Sistema:</strong> GESPRECON v2.0
            <br />
            <strong>Soporte:</strong>{" "}
            <Link href="mailto:e3.asesorias.consultorias@gmail.com" style={link}>
              e3.asesorias.consultorias@gmail.com
            </Link>
          </Text>

          <Text style={footerNote}>
            Si no solicitaste este código, tu cuenta podría estar siendo atacada. 
            Contacta inmediatamente a soporte.
          </Text>
        </Container>
      </Body>
    </Html>
  );
};

export default GespreconRecuperacion;

// Estilos
const main = {
  backgroundColor: "#f6f9fc",
  fontFamily: '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Ubuntu,sans-serif',
};

const container = {
  backgroundColor: "#ffffff",
  margin: "0 auto",
  padding: "20px 0 48px",
  marginBottom: "64px",
  borderRadius: "8px",
  boxShadow: "0 4px 6px rgba(0, 0, 0, 0.1)",
};

const logoSection = {
  padding: "32px 20px",
  textAlign: "center" as const,
};

const logo = {
  margin: "0 auto",
  borderRadius: "8px",
};

const h1 = {
  color: "#1e293b",
  fontSize: "28px",
  fontWeight: "bold",
  textAlign: "center" as const,
  margin: "30px 0",
  padding: "0 20px",
};

const text = {
  color: "#374151",
  fontSize: "16px",
  lineHeight: "26px",
  padding: "0 40px",
  marginBottom: "16px",
};

const codeBox = {
  backgroundColor: "#eff6ff",
  border: "3px solid #3b82f6",
  borderRadius: "12px",
  margin: "32px 40px",
  padding: "32px 24px",
  textAlign: "center" as const,
};

const codeTitle = {
  color: "#1e40af",
  fontSize: "18px",
  fontWeight: "600",
  margin: "0 0 20px 0",
};

const codeDisplay = {
  backgroundColor: "#ffffff",
  border: "2px dashed #3b82f6",
  borderRadius: "8px",
  color: "#1e40af",
  fontFamily: "monospace",
  fontSize: "36px",
  fontWeight: "bold",
  textAlign: "center" as const,
  padding: "20px",
  margin: "16px 0",
  letterSpacing: "8px",
};

const codeNote = {
  color: "#6b7280",
  fontSize: "13px",
  margin: "12px 0 0 0",
  fontStyle: "italic",
};

const infoBox = {
  backgroundColor: "#f0f9ff",
  border: "1px solid #38bdf8",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
};

const infoTitle = {
  color: "#075985",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const infoText = {
  color: "#0c4a6e",
  fontSize: "14px",
  lineHeight: "22px",
  margin: "6px 0",
};

const securityBox = {
  backgroundColor: "#f7fee7",
  border: "1px solid #84cc16",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
};

const securityTitle = {
  color: "#3f6212",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const securityText = {
  color: "#4d7c0f",
  fontSize: "14px",
  lineHeight: "22px",
  margin: "6px 0",
};

const hr = {
  borderColor: "#e5e7eb",
  margin: "32px 40px",
};

const footer = {
  color: "#6b7280",
  fontSize: "13px",
  lineHeight: "22px",
  textAlign: "center" as const,
  padding: "0 40px",
};

const footerNote = {
  color: "#dc2626",
  fontSize: "12px",
  lineHeight: "20px",
  textAlign: "center" as const,
  padding: "8px 40px 0",
  fontWeight: "600",
};

const link = {
  color: "#3b82f6",
  textDecoration: "underline",
};
