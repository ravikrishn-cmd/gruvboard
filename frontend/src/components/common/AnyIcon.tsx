import { icons, Box } from "lucide-react";

/** Looks up a kebab-case name in the full Lucide set. Import lazily: this is large. */
export default function AnyIcon({ name, className }: { name: string; className?: string }) {
  const key = name
    .split("-")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join("");
  const Icon = icons[key as keyof typeof icons] ?? Box;
  return <Icon className={className} />;
}
