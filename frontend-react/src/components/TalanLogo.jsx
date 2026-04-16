export default function TalanLogo({ height = 38 }) {
  return (
    <img
      src="/t_logo.png"
      alt="Talan"
      style={{ height, width: 'auto', display: 'block', objectFit: 'contain', flexShrink: 0 }}
    />
  )
}
