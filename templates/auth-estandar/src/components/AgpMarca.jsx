// Logo corporativo de AGP (arco + AGP) trazado del logo oficial: el mismo del sidebar de la Mesa (AgpBrand).
// Lo usa la pantalla de login estándar. Es autónomo: los colores llegan por props, sin depender del CSS global.
// El arco lleva la clase .agp-marca-arco para que el login pueda animar su brillo.
const ARCO =
  "M4.0 53.3L5.3 54.7L46.3 34.7L90.3 21.7L148.3 13.7L202.3 13.7L233.3 16.7L276.3 25.7L306.3 35.7L347.7 55.3L340.3 48.0L320.3 35.0L298.3 24.0L272.3 14.0L230.3 4.0L194.3 0.0L141.3 1.0L88.3 11.0L69.3 17.0L37.3 31.0Z";
const LETRAS =
  "M228.0 49.3L228.0 97.3L229.3 98.7L241.3 98.7L242.7 97.3L242.7 62.3L244.3 60.7L275.3 60.7L278.0 63.3L278.0 72.3L275.3 75.0L257.3 75.0L256.0 76.3L256.0 85.3L257.3 86.7L285.3 86.7L286.3 85.7L288.3 85.7L290.7 83.3L291.7 78.3L292.7 77.3L292.7 56.3L289.3 50.0L285.3 48.0L229.3 48.0ZM141.0 54.3L139.0 60.3L139.0 89.3L141.0 94.3L144.3 97.7L147.3 98.7L203.3 98.7L205.7 96.3L205.7 76.3L204.3 75.0L191.3 75.0L190.0 76.3L190.0 84.3L188.3 86.0L155.3 86.0L153.7 84.3L153.7 63.3L156.3 60.7L202.3 60.7L203.7 59.3L203.7 49.3L202.3 48.0L149.3 48.0L146.3 49.0ZM47.0 96.3L48.3 98.7L83.3 98.7L84.7 97.3L84.7 88.3L82.3 86.0L73.3 86.0L72.7 83.3L82.7 64.3L85.3 62.7L89.0 67.3L104.0 96.3L106.3 98.7L121.3 98.7L122.7 97.3L115.7 83.3L113.7 81.3L108.7 70.3L106.7 68.3L102.7 59.3L100.7 57.3L97.7 50.3L95.3 48.0L74.3 48.0L72.0 50.3L67.0 61.3L65.0 63.3L55.0 83.3L53.0 85.3L50.0 92.3Z";

export default function AgpMarca({ width = 132, colorArco = "#A9DBE6", colorLetras = "#FFFFFF", className = "" }) {
  return (
    <svg
      className={`agp-marca ${className}`.trim()}
      viewBox="0 0 347.67 98.67"
      width={width}
      height={Math.round((width * 98.67) / 347.67)}
      role="img"
      aria-label="AGP"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path className="agp-marca-arco" fill={colorArco} d={ARCO} />
      <path className="agp-marca-letras" fill={colorLetras} d={LETRAS} />
    </svg>
  );
}
