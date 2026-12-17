import { useAuth } from "../contexts/AuthContext";
import AgpMarca from "../components/AgpMarca";
import Icon from "../components/Icon";
import { appInfo } from "../config/msal";
import "../styles/login-estandar.css";

// Pantalla de login estándar de AGP, diseño «Horizonte AGP» (IT, 2026-12-17). Se copia sin cambios: los estilos y animaciones viven en
// login-estandar.css. Lo único propio de cada desarrollo es su nombre, que entrega la API (appName) y la Mesa fija al desplegar.
export default function LoginScreen() {
  const { login, loginError, loginLoading } = useAuth();
  const t = (texto) => texto;   // sin diccionario de idiomas: la pantalla va en español
  const nombreDesarrollo = appInfo.nombre || "Nombre del desarrollo";

  return (
    <div id="login-screen" className="screen active login-agp" data-agp-login="estandar">
      <div className="login-fondo" aria-hidden="true">
        <div className="login-aurora login-aurora--1" />
        <div className="login-aurora login-aurora--2" />
        <div className="login-aurora login-aurora--3" />
        <div className="login-anillo login-orbita--exterior" />
        <div className="login-anillo login-orbita--interior" />
        <div className="login-anillo login-chispa login-chispa--exterior" />
        <div className="login-anillo login-chispa login-chispa--interior" />
        <div className="login-anillo login-halo" />
        <div className="login-anillo login-planeta" />
        <div className="login-anillo login-chispa--horizonte" />
      </div>

      <header className="login-cabecera login-entra">
        <AgpMarca width={132} className="login-logo" />
      </header>

      <main className="login-cuerpo">
        <div className="login-marca login-entra login-entra--1">
          <span className="login-antetitulo">{t("AGP Colombia")}</span>
          <h1 className="login-titulo">{nombreDesarrollo}</h1>
        </div>

        <section className="login-tarjeta login-entra login-entra--2" aria-labelledby="login-tarjeta-titulo">
          <h2 id="login-tarjeta-titulo" className="login-tarjeta-titulo">{t("Accede a tu cuenta")}</h2>
          <p className="login-tarjeta-texto">{t("Accede con tu cuenta corporativa de Microsoft")}</p>

          {loginError && (
            <div id="login-error" className="login-error" role="alert">{t(loginError)}</div>
          )}

          {loginLoading ? (
            <div id="login-loading" className="login-cargando" role="status">
              <span className="login-barrido" aria-hidden="true" />
              {t("Conectando con Microsoft…")}
            </div>
          ) : (
            <button id="ms-login-btn" type="button" className="login-boton" onClick={login}>
              <span className="login-barrido" aria-hidden="true" />
              <span className="login-boton-texto">{t("Iniciar sesión")}</span>
            </button>
          )}

          <p className="login-correo">{t("Utiliza tu correo")} <strong>@agpglass.com</strong></p>
          <div className="login-separador" />
          <p className="login-exclusivo"><Icon name="lock" size={14} /> {t("Acceso exclusivo para empleados AGP Colombia")}</p>
        </section>
      </main>

      <footer className="login-pie login-entra login-entra--3">{t("AGP Colombia · Tecnología de la Información")}</footer>
    </div>
  );
}
