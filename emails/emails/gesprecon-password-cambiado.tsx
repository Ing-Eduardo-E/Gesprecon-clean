import {
  Body,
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

interface GespreconPasswordCambiadoProps {
  nombreCompleto?: string;
  empresa?: string;
}

export const GespreconPasswordCambiado = ({
  nombreCompleto = "Usuario Ejemplo",
  empresa = "Personería Municipal de Albán",
}: GespreconPasswordCambiadoProps) => {
  const previewText = "Contraseña cambiada exitosamente - GESPRECON";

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

          <Heading style={h1}>✅ Contraseña Cambiada</Heading>
          
          <Text style={text}>
            Hola <strong>{nombreCompleto}</strong>,
          </Text>

          <Text style={text}>
            Tu contraseña en <strong>GESPRECON</strong> ha sido cambiada exitosamente.
          </Text>

          <Section style={successBox}>
            <Text style={successIcon}>🔒</Text>
            <Text style={successTitle}>
              Cambio de contraseña confirmado
            </Text>
            <Text style={successMessage}>
              Tu cuenta ahora está protegida con tu nueva contraseña.
              Ya puedes iniciar sesión con normalidad.
            </Text>
          </Section>

          <Section style={infoBox}>
            <Text style={infoTitle}>⚠️ ¿No fuiste tú?</Text>
            <Text style={infoText}>
              Si no realizaste este cambio, tu cuenta podría estar comprometida.
              Contacta inmediatamente a soporte para recuperar el acceso.
            </Text>
          </Section>

          <Hr style={hr} />

          <Section style={tipsBox}>
            <Text style={tipsTitle}>💡 Consejos de seguridad:</Text>
            <Text style={tipText}>
              • Usa contraseñas únicas para cada sistema
            </Text>
            <Text style={tipText}>
              • No compartas tu contraseña con nadie
            </Text>
            <Text style={tipText}>
              • Cambia tu contraseña periódicamente
            </Text>
            <Text style={tipText}>
              • Mantén tu email de recuperación actualizado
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
            Este es un mensaje automático de confirmación. 
            No es necesario que respondas este email.
          </Text>
        </Container>
      </Body>
    </Html>
  );
};

export default GespreconPasswordCambiado;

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

const successBox = {
  backgroundColor: "#f0fdf4",
  border: "2px solid #22c55e",
  borderRadius: "12px",
  margin: "32px 40px",
  padding: "32px 24px",
  textAlign: "center" as const,
};

const successIcon = {
  fontSize: "48px",
  margin: "0 0 16px 0",
};

const successTitle = {
  color: "#15803d",
  fontSize: "20px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const successMessage = {
  color: "#166534",
  fontSize: "15px",
  lineHeight: "24px",
  margin: "0",
};

const infoBox = {
  backgroundColor: "#fef2f2",
  border: "1px solid #fca5a5",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
};

const infoTitle = {
  color: "#991b1b",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const infoText = {
  color: "#7f1d1d",
  fontSize: "14px",
  lineHeight: "22px",
  margin: "0",
};

const tipsBox = {
  backgroundColor: "#f0f9ff",
  border: "1px solid #38bdf8",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
};

const tipsTitle = {
  color: "#075985",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const tipText = {
  color: "#0c4a6e",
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
  color: "#9ca3af",
  fontSize: "12px",
  lineHeight: "20px",
  textAlign: "center" as const,
  padding: "8px 40px 0",
  fontStyle: "italic",
};

const link = {
  color: "#3b82f6",
  textDecoration: "underline",
};
