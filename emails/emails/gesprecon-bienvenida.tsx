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
import './gesprecon-bienvenida.css';

interface GespreconBienvenidaProps {
  nombreCompleto?: string;
  email?: string;
  passwordTemporal?: string;
  empresa?: string;
  adminCreador?: string;
  loginUrl?: string;
}

export const GespreconBienvenida = ({
  nombreCompleto = "Usuario Ejemplo",
  email = "usuario@ejemplo.com",
  passwordTemporal = "Temp1234!@#",
  empresa = "Personería Municipal de Albán",
  adminCreador = "Administrador del Sistema",
  loginUrl = "http://localhost:5173/auth/login",
}: GespreconBienvenidaProps) => {
  const previewText = `Bienvenido a GESPRECON - Credenciales de acceso`;

  return (
    <Html>
      <Head />
      <Preview>{previewText}</Preview>
      <Body style={main}>
        <Container style={container}>
          {/* Logo */}
          <Section style={logoSection}>
            <Img
              src="https://raw.githubusercontent.com/Ing-Eduardo-E/Gesprecon/master/frontend/src/img/logotipo.png"
              width="80"
              height="80"
              alt="GESPRECON"
              style={logo}
            />
          </Section>

          {/* Encabezado */}
          <Heading style={h1}>¡Bienvenido a GESPRECON!</Heading>
          
          <Text style={text}>
            Hola <strong>{nombreCompleto}</strong>,
          </Text>

          <Text style={text}>
            {adminCreador} ha creado una cuenta para ti en <strong>GESPRECON</strong> 
            - Sistema de Gestión Presupuestal y Contable para {empresa}.
          </Text>

          {/* Credenciales */}
          <Section style={credentialsBox}>
            <Text style={credentialsTitle}>
              📧 Tus credenciales de acceso
            </Text>
            
            <Text style={credentialItem}>
              <strong>Usuario:</strong> {email}
            </Text>
            
            <Text style={credentialItem}>
              <strong>Contraseña temporal:</strong>{" "}
              <code className="password-code">{passwordTemporal}</code>
            </Text>
          </Section>

          {/* Botón de acceso */}
          <Section style={buttonContainer}>
            <Button style={button} href={loginUrl}>
              Iniciar Sesión
            </Button>
          </Section>

          {/* Instrucciones */}
          <Section style={instructionsBox}>
            <Text style={instructionsTitle}>⚠️ Instrucciones importantes:</Text>
            <Text style={instruction}>
              1. Ingresa al sistema usando las credenciales proporcionadas
            </Text>
            <Text style={instruction}>
              2. Al primer inicio de sesión, se te pedirá cambiar tu contraseña
            </Text>
            <Text style={instruction}>
              3. Crea una contraseña segura que incluya mayúsculas, minúsculas, números y símbolos
            </Text>
            <Text style={instruction}>
              4. Nunca compartas tus credenciales con otras personas
            </Text>
          </Section>

          <Hr style={hr} />

          {/* Footer */}
          <Text style={footer}>
            Este email fue enviado por el sistema GESPRECON v2.0
            <br />
            Si tienes algún problema para acceder, contacta a soporte:{" "}
            <Link href="mailto:e3.asesorias.consultorias@gmail.com" style={link}>
              e3.asesorias.consultorias@gmail.com
            </Link>
          </Text>

          <Text style={footerNote}>
            Por seguridad, esta contraseña temporal expirará después del primer uso.
          </Text>
        </Container>
      </Body>
    </Html>
  );
};

export default GespreconBienvenida;

// Estilos
const main = {
  backgroundColor: "#f6f9fc",
  fontFamily:
    '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Ubuntu,sans-serif',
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
  backgroundColor: "#f1f5f9",
  border: "2px solid #3b82f6",
  borderRadius: "8px",
  margin: "32px 40px",
  padding: "24px",
};

const credentialsTitle = {
  color: "#1e40af",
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

const passwordCode = {
  backgroundColor: "#ffffff",
  border: "1px solid #e2e8f0",
  borderRadius: "4px",
  color: "#dc2626",
  fontFamily: "monospace",
  fontSize: "16px",
  fontWeight: "bold",
  padding: "4px 8px",
};

const buttonContainer = {
  textAlign: "center" as const,
  margin: "32px 0",
};

const button = {
  backgroundColor: "#3b82f6",
  borderRadius: "6px",
  color: "#ffffff",
  fontSize: "16px",
  fontWeight: "600",
  textDecoration: "none",
  textAlign: "center" as const,
  display: "inline-block",
  padding: "14px 40px",
};

const instructionsBox = {
  backgroundColor: "#fef3c7",
  border: "1px solid #fbbf24",
  borderRadius: "8px",
  margin: "32px 40px",
  padding: "20px",
};

const instructionsTitle = {
  color: "#92400e",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const instruction = {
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
