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

interface GespreconCambioRolProps {
  nombreCompleto?: string;
  rolAnterior?: string;
  rolNuevo?: string;
  empresa?: string;
  adminModificador?: string;
}

export const GespreconCambioRol = ({
  nombreCompleto = "Usuario Ejemplo",
  rolAnterior = "Usuario Consulta",
  rolNuevo = "Administrador Presupuestal",
  empresa = "Personería Municipal de Albán",
  adminModificador = "Admin Sistema",
}: GespreconCambioRolProps) => {
  const previewText = "Cambio de rol en GESPRECON";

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

          <Heading style={h1}>🔄 Cambio de Rol</Heading>
          
          <Text style={text}>
            Hola <strong>{nombreCompleto}</strong>,
          </Text>

          <Text style={text}>
            Te informamos que <strong>{adminModificador}</strong> ha actualizado tu rol 
            en el sistema <strong>GESPRECON</strong> de {empresa}.
          </Text>

          <Section style={changeBox}>
            <Text style={changeTitle}>📊 Cambios realizados:</Text>
            
            <Section style={roleComparison}>
              <div style={roleItem}>
                <Text style={roleLabel}>Rol anterior:</Text>
                <Text style={roleOld}>{rolAnterior}</Text>
              </div>
              
              <Text style={arrow}>→</Text>
              
              <div style={roleItem}>
                <Text style={roleLabel}>Nuevo rol:</Text>
                <Text style={roleNew}>{rolNuevo}</Text>
              </div>
            </Section>
          </Section>

          <Section style={infoBox}>
            <Text style={infoTitle}>ℹ️ Qué significa esto:</Text>
            <Text style={infoText}>
              • Tus permisos y accesos en el sistema han sido modificados
            </Text>
            <Text style={infoText}>
              • Al iniciar sesión, verás las nuevas opciones disponibles
            </Text>
            <Text style={infoText}>
              • Algunas funciones podrían estar disponibles o restringidas
            </Text>
            <Text style={infoText}>
              • Consulta con {adminModificador} si tienes dudas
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
            Este es un mensaje automático. Si tienes preguntas sobre tus nuevos permisos, 
            contacta a tu administrador.
          </Text>
        </Container>
      </Body>
    </Html>
  );
};

export default GespreconCambioRol;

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

const changeBox = {
  backgroundColor: "#f0fdf4",
  border: "2px solid #22c55e",
  borderRadius: "12px",
  margin: "32px 40px",
  padding: "24px",
};

const changeTitle = {
  color: "#15803d",
  fontSize: "18px",
  fontWeight: "600",
  margin: "0 0 20px 0",
  textAlign: "center" as const,
};

const roleComparison = {
  display: "flex",
  alignItems: "center",
  justifyContent: "space-around",
  gap: "16px",
  margin: "16px 0",
};

const roleItem = {
  flex: "1",
  textAlign: "center" as const,
};

const roleLabel = {
  color: "#6b7280",
  fontSize: "12px",
  fontWeight: "500",
  textTransform: "uppercase" as const,
  margin: "0 0 8px 0",
};

const roleOld = {
  backgroundColor: "#fee2e2",
  border: "1px solid #f87171",
  borderRadius: "6px",
  color: "#991b1b",
  fontSize: "14px",
  fontWeight: "600",
  padding: "12px 16px",
  margin: "0",
};

const roleNew = {
  backgroundColor: "#dcfce7",
  border: "1px solid #4ade80",
  borderRadius: "6px",
  color: "#166534",
  fontSize: "14px",
  fontWeight: "600",
  padding: "12px 16px",
  margin: "0",
};

const arrow = {
  color: "#22c55e",
  fontSize: "24px",
  fontWeight: "bold",
  margin: "0",
};

const infoBox = {
  backgroundColor: "#eff6ff",
  border: "1px solid #60a5fa",
  borderRadius: "8px",
  margin: "24px 40px",
  padding: "20px",
};

const infoTitle = {
  color: "#1e40af",
  fontSize: "16px",
  fontWeight: "600",
  margin: "0 0 12px 0",
};

const infoText = {
  color: "#1e3a8a",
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
