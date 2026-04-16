export default function Alert({ type = 'info', children }) {
  return (
    <div className={`notice notice-${type}`}>
      {children}
    </div>
  )
}
