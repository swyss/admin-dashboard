// Offline-friendly demo images (SVG landscapes as data URLs, no external hosts).
export function demoImage(seed = 0, width = 800, height = 450): string {
  const hue = (seed * 57) % 360
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}">
  <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="hsl(${hue},70%,72%)"/><stop offset="1" stop-color="hsl(${(hue + 40) % 360},60%,45%)"/>
  </linearGradient></defs>
  <rect width="100%" height="100%" fill="url(#g)"/>
  <circle cx="${width * 0.75}" cy="${height * 0.28}" r="${height * 0.1}" fill="hsl(${(hue + 180) % 360},90%,88%)"/>
  <path d="M0 ${height * 0.75} L${width * 0.25} ${height * 0.45} L${width * 0.45} ${height * 0.7} L${width * 0.65} ${height * 0.4} L${width} ${height * 0.78} V${height} H0Z" fill="hsl(${hue},35%,28%)" opacity=".85"/>
  <path d="M0 ${height * 0.88} Q${width * 0.3} ${height * 0.72} ${width * 0.6} ${height * 0.86} T${width} ${height * 0.82} V${height} H0Z" fill="hsl(${hue},30%,18%)"/>
</svg>`
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}
