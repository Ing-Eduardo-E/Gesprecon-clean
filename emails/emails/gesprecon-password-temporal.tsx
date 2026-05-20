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

interface GespreconPasswordTemporalProps {
  nombreCompleto?: string;
  email?: string;
  passwordTemporal?: string;
  empresa?: string;
  motivo?: string;
  loginUrl?: string;
}

export const GespreconPasswordTemporal = ({
  nombreCompleto = "Usuario Ejemplo",
  email = "usuario@ejemplo.com",
  passwordTemporal = "Temp1234!@#",
  empresa = "Personería Municipal de Albán",
  motivo = "solicitud de restablecimiento",
  loginUrl = "http://localhost:5173/auth/login",
}: GespreconPasswordTemporalProps) => {
  const previewText = "Nueva contraseña temporal - GESPRECON";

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

          <Heading style={h1}>🔒 Nueva Contraseña Temporal</Heading>
          
          <Text style={text}>
            Hola <strong>{nombreCompleto}</strong>,
          </Text>

          <Text style={text}>
            Se ha generado una nueva contraseña temporal para tu cuenta en <strong>GESPRECON</strong> 
            debido a: <em>{motivo}</em>.
          </Text>

          <Section style={credentialsBox}>
            <Text style={credentialsTitle}>
              🔑 Tu nueva contraseña temporal
            </Text>
            
            <Text style={credentialItem}>
              <strong>Usuario:</strong> {email}
            </Text>
            
            <Text style={credentialItem}>
              <strong>Contraseña temporal:</strong>
            </Text>
            <Text style={passwordDisplay}>
              {passwordTemporal}
            </Text>
          </Section>

          <Section style={buttonContainer}>
            <Button style={button} href={loginUrl}>
              Iniciar Sesión Ahora
            </Button>
          </Section>

          <Section style={warningBox}>
            <Text style={warningTitle}>⚠️ Medidas de seguridad:</Text>
            <Text style={warningText}>
              • Esta contraseña es temporal y debe cambiarse al iniciar sesión
            </Text>
            <Text style={warningText}>
              • Si no solicitaste este cambio, contacta inmediatamente a soporte
            </Text>
            <Text style={warningText}>
              • Por seguridad, cambia tu contraseña por una que solo tú conozcas
            </Text>
            <Text style={warningText}>
              • Este enlace expirará en 24 horas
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
            Si no reconoces esta actividad, tu cuenta podría estar comprometida. 
            Contacta a soporte de inmediato.
          </Text>
        </Container>
      </Body>
    </Html>
  );
};

export default GespreconPasswordTemporal;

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

const credentialsBox = {
  backgroundColor: "#fef2f2",
  border: "2px solid #ef4444",
  borderRadius: "8px",
  margin: "32px 40px",
  padding: "24px",
};

const credentialsTitle = {
  color: "#991b1b",
  fontSize: "18px",
  fontWeight: "600",
  margin: "0 0 16px 0",
};

const credentialItem = {
  color: "#374151",
  fontSize: "15px",
  lineHeight: "24px",
  margin: "8px 0",
};

const passwordDisplay = {
  backgroundColor: "#ffffff",
  border: "2px solid #dc2626",
  borderRadius: "6px",
  color: "#dc2626",
  fontFamily: "monospace",
  fontSize: "22px",
  fontWeight: "bold",
  textAlign: "center" as const,
  padding: "16px",
  margin: "12px 0",
  letterSpacing: "2px",
};

const buttonContainer = {
  textAlign: "center" as const,
  margin: "32px 0",
};

const button = {
  backgroundColor: "#ef4444",
  borderRadius: "6px",
  color: "#ffffff",
  fontSize: "16px",
  fontWeight: "600",
  textDecoration: "none",
  textAlign: "center" as const,
  display: "inline-block",
  padding: "14px 40px",
};

const warningBox = {
  backgroundColor: "#fef3c7",
  border: "1px solid #f59e0b",
  borderRadius: "8px",
  margin: "32px 40px",
  padding: "20px",
};

const warningTitle = {
  color: "#92400e",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const warningText = {
  color: "#78350f",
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
