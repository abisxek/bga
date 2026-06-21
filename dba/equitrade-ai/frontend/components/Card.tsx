export default function Card({
  children,
  className = "",
  onClick,
}: {
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
}) {
  return (
    <div
      className={`rounded-xl p-4 ${className}`}
      style={{ backgroundColor: "var(--bg-card)", border: "1px solid var(--border)" }}
      onClick={onClick}
    >
      {children}
    </div>
  );
}
