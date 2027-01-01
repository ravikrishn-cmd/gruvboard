import { lazy, Suspense } from "react";
import {
  Activity,
  Box,
  Brain,
  ChartLine,
  Container,
  Database,
  FileText,
  Files,
  HardDrive,
  History,
  Images,
  LayoutDashboard,
  MessageSquare,
  Network,
  Plug,
  ScanEye,
  Search,
  Settings,
  Shield,
  TextSearch,
  type LucideIcon,
} from "lucide-react";

// Icons in the main bundle. Any other Lucide name in config.toml still works, but
// loads the full icon set on demand. Add icons you use often here.
const bundled: Record<string, LucideIcon> = {
  activity: Activity,
  box: Box,
  brain: Brain,
  "chart-line": ChartLine,
  container: Container,
  database: Database,
  "file-text": FileText,
  files: Files,
  "hard-drive": HardDrive,
  history: History,
  images: Images,
  "layout-dashboard": LayoutDashboard,
  "message-square": MessageSquare,
  network: Network,
  plug: Plug,
  "scan-eye": ScanEye,
  search: Search,
  settings: Settings,
  shield: Shield,
  "text-search": TextSearch,
};

const AnyIcon = lazy(() => import("./AnyIcon"));

export function AppIcon({ name, className }: { name: string; className?: string }) {
  const Icon = bundled[name];
  if (Icon) return <Icon className={className} />;
  return (
    <Suspense fallback={<Box className={className} />}>
      <AnyIcon name={name} className={className} />
    </Suspense>
  );
}
