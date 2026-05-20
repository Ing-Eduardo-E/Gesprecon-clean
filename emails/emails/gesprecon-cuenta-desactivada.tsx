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

interface GespreconCuentaDesactivadaProps {
  nombreCompleto?: string;
  motivo?: string;
  empresa?: string;
  adminDesactivador?: string;
}

export const GespreconCuentaDesactivada = ({
  nombreCompleto = "Usuario Ejemplo",
  motivo = "por solicitud administrativa",
  empresa = "Personería Municipal de Albán",
  adminDesactivador = "Admin Sistema",
}: GespreconCuentaDesactivadaProps) => {
  const previewText = "Cuenta desactivada - GESPRECON";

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

          <Heading style={h1}>🚫 Cuenta Desactivada</Heading>
          
          <Text style={text}>
            Hola <strong>{nombreCompleto}</strong>,
          </Text>

          <Text style={text}>
            Te informamos que <strong>{adminDesactivador}</strong> ha desactivado tu cuenta 
            en el sistema <strong>GESPRECON</strong> de {empresa}.
          </Text>

          <Section style={warningBox}>
            <Text style={warningTitle}>⚠️ Información importante:</Text>
            
            <Text style={warningItem}>
              <strong>Motivo:</strong> {motivo}
            </Text>
            
            <Text style={warningItem}>
              <strong>Estado:</strong> Tu acceso al sistema ha sido suspendido
            </Text>
            
            <Text style={warningItem}>
              <strong>Efecto:</strong> No podrás iniciar sesión ni acceder a recursos
            </Text>
          </Section>

          <Section style={actionBox}>
            <Text style={actionTitle}>📋 Qué significa esto:</Text>
            <Text style={actionText}>
              • Ya no puedes acceder al sistema GESPRECON
            </Text>
            <Text style={actionText}>
              • Tus datos permanecen en el sistema pero inaccesibles para ti
            </Text>
            <Text style={actionText}>
              • Si crees que esto es un error, contacta a {adminDesactivador}
            </Text>
            <Text style={actionText}>
              • Para reactivar tu cuenta, un administrador debe hacerlo manualmente
            </Text>
          </Section>

          <Hr style={hr} />

          <Section style={contactBox}>
            <Text style={contactTitle}>📞 Necesitas ayuda?</Text>
            <Text style={contactText}>
              Si consideras que la desactivación fue realizada por error o deseas 
              solicitar la reactivación de tu cuenta, por favor contacta:
            </Text>
            <Text style={contactInfo}>
              <strong>Administrador:</strong> {adminDesactivador}
            </Text>
            <Text style={contactInfo}>
              <strong>Soporte técnico:</strong>{" "}
              <Link href="mailto:e3.asesorias.consultorias@gmail.com" style={link}>
                e3.asesorias.consultorias@gmail.com
              </Link>
            </Text>
          </Section>

          <Hr style={hr} />

          <Text style={footer}>
            <strong>Empresa:</strong> {empresa}
            <br />
            <strong>Sistema:</strong> GESPRECON v2.0
            <br />
            Este es un mensaje automático del sistema
          </Text>

          <Text style={footerNote}>
            IMPORTANTE: Tus credenciales han sido revocadas y ya no son válidas. 
            Cualquier intento de acceso será registrado.
          </Text>
        </Container>
      </Body>
    </Html>
  );
};

export default GespreconCuentaDesactivada;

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

const warningBox = {
  backgroundColor: "#fef2f2",
  border: "3px solid #ef4444",
  borderRadius: "12px",
  margin: "32px 40px",
  padding: "24px",
};

const warningTitle = {
  color: "#991b1b",
  fontSize: "18px",
  fontWeight: "600",
  margin: "0 0 16px 0",
  textAlign: "center" as const,
};

const warningItem = {
  color: "#7f1d1d",
  fontSize: "15px",
  lineHeight: "24px",
  margin: "12px 0",
  padding: "8px 12px",
  backgroundColor: "#ffffff",
  borderRadius: "6px",
};

const actionBox = {
  backgroundColor: "#fffbeb",
  border: "1px solid #fbbf24",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
};

const actionTitle = {
  color: "#92400e",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const actionText = {
  color: "#78350f",
  fontSize: "14px",
  lineHeight: "22px",
  margin: "6px 0",
};

const contactBox = {
  backgroundColor: "#f0f9ff",
  border: "1px solid #38bdf8",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
  textAlign: "center" as const,
};

const contactTitle = {
  color: "#075985",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const contactText = {
  color: "#0c4a6e",
  fontSize: "14px",
  lineHeight: "22px",
  margin: "12px 0",
};

const contactInfo = {
  color: "#0c4a6e",
  fontSize: "14px",
  lineHeight: "24px",
  margin: "8px 0",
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
